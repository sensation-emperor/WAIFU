# Import sqlite3 module to manage relational database memory
import sqlite3
# Import JSON utility library to serialize and deserialize payloads
import json
# Import time module to record event and session timestamps
import time
# Import os module to check directory existence
import os
# Import logging library to record error logs
import logging
# Import chromadb module for semantic memory storage
import chromadb
# Import embedding functions helper from chromadb package
from chromadb.utils import embedding_functions

# Get the logger object configured for the server
logger = logging.getLogger("WaifuServer")

# Class definition managing SQLite3 and ChromaDB database interactions
class DBManager:
    # Initialize the database connections
    def __init__(self, db_path="waifu_memory.db", chroma_path="chroma_db"):
        # Store database files path
        self.db_path = db_path
        # Store vector database folders path
        self.chroma_path = chroma_path
        # Initialize SQLite schemas
        self._init_db()
        # Initialize Chroma databases
        self._init_chroma()

    # Initialize Vector DB collections using ChromaDB and SentenceTransformer
    def _init_chroma(self):
        try:
            # Instantiate Chroma Persistent Client pointing to specified directory
            self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
            # Load SentenceTransformer model 'all-MiniLM-L6-v2' to compute embeddings
            self.emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
            
            # Retrieve or create collection for session summaries
            self.memory_collection = self.chroma_client.get_or_create_collection(
                name="session_summaries",
                embedding_function=self.emb_fn
            )
            
            # Retrieve or create collection for user facts
            self.facts_collection = self.chroma_client.get_or_create_collection(
                name="user_facts",
                embedding_function=self.emb_fn
            )
        except Exception as e:
            # Log failure to initialize Chroma DB collections
            logger.error(f"Failed to initialize ChromaDB: {e}")
            self.memory_collection = None
            self.facts_collection = None

    # Initialize SQLite database structures and create tables if missing
    def _init_db(self):
        # Establish connection with local sqlite db file using context manager
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Execute SQL statement creating 'events' table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    type TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    session_id TEXT NOT NULL
                )
            """)
            
            # Execute SQL statement creating 'sessions' summary table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    start_time REAL NOT NULL,
                    summary TEXT
                )
            """)
            
            # Execute SQL statement creating 'user_facts' table storing extracted facts
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT UNIQUE NOT NULL,
                    confidence REAL NOT NULL DEFAULT 1.0,
                    source_session_id TEXT,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            # Save transaction changes
            conn.commit()

    # Log incoming client/server websocket payload events in database
    def log_event(self, event_type: str, payload: dict, session_id: str = "default_session"):
        # Record current timestamp
        timestamp = time.time()
        # Serialize payload dictionary to JSON string
        payload_json = json.dumps(payload)
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Insert event row into SQLite events table
            cursor.execute(
                "INSERT INTO events (timestamp, type, payload, session_id) VALUES (?, ?, ?, ?)",
                (timestamp, event_type, payload_json, session_id)
            )
            # Create session placeholder row if it does not exist
            cursor.execute(
                "INSERT OR IGNORE INTO sessions (session_id, start_time) VALUES (?, ?)",
                (session_id, timestamp)
            )
            conn.commit()

    # Retrieve recent logged events from database ordered descending
    def get_recent_events(self, limit=10):
        with sqlite3.connect(self.db_path) as conn:
            # Configure row factory to return Row objects supporting dict conversion
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # Query the events table ordered descending by event id
            cursor.execute(
                "SELECT * FROM events ORDER BY id DESC LIMIT ?",
                (limit,)
            )
            # Return list of dictionaries mapping column keys to values
            return [dict(row) for row in cursor.fetchall()]

    # Save generated session summary to both SQLite database and Chroma vector collection
    def save_session_summary(self, session_id: str, summary: str):
        # Record current timestamp
        timestamp = time.time()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Update summary text field in sessions table
            cursor.execute(
                "INSERT INTO sessions (session_id, start_time, summary) VALUES (?, ?, ?) "
                "ON CONFLICT(session_id) DO UPDATE SET summary=excluded.summary",
                (session_id, timestamp, summary)
            )
            conn.commit()

        # Save to Chroma DB vector collection if active
        if self.memory_collection is not None:
            try:
                # Upsert summary string with session metadata
                self.memory_collection.upsert(
                    documents=[summary],
                    metadatas=[{"session_id": session_id, "timestamp": timestamp}],
                    ids=[session_id]
                )
            except Exception as e:
                # Log vector collection update failures
                logger.error(f"Failed to upsert summary to ChromaDB: {e}")

    # Query Chroma vector collection to retrieve contextually similar past session summaries
    def query_memory(self, prompt: str, n_results: int = 3) -> list[str]:
        if self.memory_collection is None:
            return []
        try:
            # Return empty list if collection contains no summaries
            if self.memory_collection.count() == 0:
                return []
            # Run similarity search query using embedding function
            results = self.memory_collection.query(
                query_texts=[prompt],
                n_results=min(n_results, self.memory_collection.count())
            )
            # Return matching summary texts
            return results.get('documents', [[]])[0]
        except Exception as e:
            logger.error(f"Failed to query ChromaDB memory: {e}")
            return []

    # Get recent sessions and summaries from database
    def get_recent_summaries(self, limit=3):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            # Retrieve summaries that are not empty sorted by start time
            cursor.execute(
                "SELECT session_id, summary FROM sessions WHERE summary IS NOT NULL AND summary != '' "
                "ORDER BY start_time DESC LIMIT ?",
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]

    # --- USER FACTS MEMORY METHODS ---

    # Add a new permanent user fact to SQLite database and Chroma vector collection
    def add_user_fact(self, fact: str, source_session: str, confidence: float = 1.0):
        # Record current timestamp
        now = time.time()
        fact_id = None
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            try:
                # Attempt to insert new unique fact row into SQLite user_facts table
                cursor.execute(
                    "INSERT INTO user_facts (fact, confidence, source_session_id, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (fact, confidence, source_session, now, now)
                )
                # Store auto-incremented primary key value of inserted row
                fact_id = cursor.lastrowid
                conn.commit()
            except sqlite3.IntegrityError:
                # Unique constraint failed, update existing fact row updated_at timestamp
                cursor.execute(
                    "UPDATE user_facts SET updated_at = ?, source_session_id = ? WHERE fact = ?",
                    (now, source_session, fact)
                )
                # Retrieve primary key id of updated fact row
                cursor.execute("SELECT id FROM user_facts WHERE fact = ?", (fact,))
                row = cursor.fetchone()
                if row:
                    fact_id = row[0]
                conn.commit()

        # Add or update the fact embedding in Chroma vector database
        if fact_id is not None and self.facts_collection is not None:
            try:
                self.facts_collection.upsert(
                    documents=[fact],
                    metadatas=[{"source_session_id": source_session, "timestamp": now, "fact_id": fact_id}],
                    ids=[str(fact_id)]
                )
            except Exception as e:
                logger.error(f"Failed to upsert fact to ChromaDB: {e}")

    # Delete a specified user fact from both SQLite database and Chroma vector collection
    def remove_user_fact(self, fact_id: int):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Execute deletion from user_facts table
            cursor.execute("DELETE FROM user_facts WHERE id = ?", (fact_id,))
            conn.commit()

        # Delete matching embedding from Chroma facts collection
        if self.facts_collection is not None:
            try:
                self.facts_collection.delete(ids=[str(fact_id)])
                logger.info(f"Deleted fact ID {fact_id} from database and Chroma.")
            except Exception as e:
                logger.error(f"Failed to delete fact from ChromaDB: {e}")

    # Query Chroma facts collection using similarity search to get matching facts context
    def query_facts(self, prompt: str, n_results: int = 3) -> list[str]:
        if self.facts_collection is None:
            return []
        try:
            if self.facts_collection.count() == 0:
                return []
            results = self.facts_collection.query(
                query_texts=[prompt],
                n_results=min(n_results, self.facts_collection.count())
            )
            return results.get('documents', [[]])[0]
        except Exception as e:
            logger.error(f"Failed to query ChromaDB facts: {e}")
            return []

    # Get a list of all saved user facts from database sorted by updated_at descending
    def get_all_facts(self) -> list[dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM user_facts ORDER BY updated_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    # --- PRIVACY WIPE & CLEANUP METHODS ---

    # Wipe the single most recent logged event from events table
    def delete_last_event(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Query the last event id
            cursor.execute("SELECT id FROM events ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            if row:
                # Delete selected event
                cursor.execute("DELETE FROM events WHERE id = ?", (row[0],))
                conn.commit()
                logger.info(f"Deleted last event ID {row[0]}")

    # Wipe all data associated with a specific session ID
    def delete_session_data(self, session_id: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE session_id = ?", (session_id,))
            cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
            conn.commit()

        # Delete corresponding vector records from Chroma collection
        if self.memory_collection is not None:
            try:
                self.memory_collection.delete(ids=[session_id])
                logger.info(f"Wiped session {session_id} from SQLite and Chroma.")
            except Exception as e:
                logger.error(f"Failed to delete session from Chroma: {e}")

    # Wipe all forwarded phone notifications from database
    def delete_all_notifications(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Query deletion for notifications
            cursor.execute("DELETE FROM events WHERE type = 'notification'")
            conn.commit()
            logger.info("Wiped all notification events from SQLite.")

    # Wipes all tables and resets Chroma Collections
    def delete_all_memories_and_facts(self):
        # 1. Clear SQLite tables
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events")
            cursor.execute("DELETE FROM sessions")
            cursor.execute("DELETE FROM user_facts")
            conn.commit()
            logger.info("Wiped SQLite tables.")

        # 2. Reset ChromaDB
        if hasattr(self, 'chroma_client'):
            try:
                # Delete session summaries collection
                try:
                    self.chroma_client.delete_collection("session_summaries")
                except: pass
                # Delete user facts collection
                try:
                    self.chroma_client.delete_collection("user_facts")
                except: pass
                
                # Re-initialize collection structures
                self._init_chroma()
                logger.info("Reset Chroma collections successfully.")
            except Exception as e:
                logger.error(f"Failed to reset Chroma collections: {e}")
