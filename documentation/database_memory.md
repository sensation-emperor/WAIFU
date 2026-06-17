# Database & Memory Engine Reference

This document describes the structured SQLite SQL schemas and vector search configurations managing the WAIFU system's long-term memory.

---

## 1. Structured SQLite3 Schema (`waifu_memory.db`)

SQLite handles relational storage. The file is created automatically on the first server boot. Connection handlers use context managers `with sqlite3.connect(...)` and enable dict-like access using `conn.row_factory = sqlite3.Row`.

```sql
-- Table logging all raw WebSocket JSON messages for audits and diagnostics
CREATE TABLE events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- Auto-incrementing primary key
    timestamp REAL NOT NULL,               -- Unix epoch float representation
    type TEXT NOT NULL,                    -- Message type identifier (e.g. "speech", "heartbeat")
    payload TEXT NOT NULL,                 -- Full JSON payload text string
    session_id TEXT NOT NULL               -- Active connection group session ID
);

-- Table keeping track of conversational sessions and their summarized summaries
CREATE TABLE sessions (
    session_id TEXT PRIMARY KEY,           -- Unique session UUID or timestamp key (e.g. "session_1781682294")
    start_time REAL NOT NULL,              -- Start epoch timestamp
    summary TEXT                           -- Context summary string generated on disconnect
);

-- Table storing extracted facts about the user's habits, preferences, and profiles
CREATE TABLE user_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- Unique auto-increment key
    fact TEXT UNIQUE NOT NULL,             -- Extracted fact statement (e.g. "User lives in Seattle")
    confidence REAL NOT NULL DEFAULT 1.0,  -- LLM confidence rating
    source_session_id TEXT,                -- Reference session where fact was extracted
    created_at REAL NOT NULL,              -- Record creation timestamp
    updated_at REAL NOT NULL               -- Record last update timestamp
);
```

---

## 2. ChromaDB Vector Store Configurations

ChromaDB coordinates semantic embeddings search to retrieve relevant memories. The folder `chroma_db/` contains these persistent vector collections.

### Embedding Model Parameters
- **Embedding Function**: `SentenceTransformerEmbeddingFunction` (from `chromadb.utils.embedding_functions`).
- **Model Name**: `all-MiniLM-L6-v2` (SentenceTransformers library).
- **Dimension**: 384 dimensions.

### Collections Structure

#### 1. `session_summaries`
- **Stored Elements**: Summary texts generated at the end of each session.
- **Metadata**:
  - `session_id`: Unique session ID string.
  - `timestamp`: Creation time float.
- **RAG Usage**:
  When the server receives a user prompt, it queries this collection using the transcript string. It retrieves the top contextually relevant summaries and appends them as historical session context inside the LLM prompt.

#### 2. `user_facts`
- **Stored Elements**: User preference facts extracted from conversation logs.
- **Metadata**:
  - `source_session_id`: Source session identifier.
  - `timestamp`: Creation timestamp.
  - `fact_id`: Matching SQLite row ID.
- **RAG Usage**:
  Sensory heartbeats and user statements query the `user_facts` collection to find relevant user profiles (e.g., name, favorite items). These are injected as active system context layers (e.g., `[User Facts Context: User likes coffee]`).

---

## 3. Fact Management & SQLite Conflict Resolution

When a WebSocket connection closes, the server attempts to save facts using the following algorithm:

1. The server queries the LLM with the conversation history and a prompt instructing it to extract user facts as a raw JSON list of strings.
2. The server parses the response into a list of fact strings.
3. For each fact, the server executes `db.add_user_fact(fact, session_id)`:
   - **Step A**: It attempts to run an `INSERT` statement into `user_facts`.
   - **Step B**: If the fact already exists, the unique constraint on the `fact` column triggers a `sqlite3.IntegrityError`.
   - **Step C**: The exception handler intercepts the error and falls back to an `UPDATE` statement, refreshing `updated_at` and `source_session_id` for the existing fact.
   - **Step D**: It queries the primary key `id` of the row.
   - **Step E**: It upserts the document into the Chroma `user_facts` collection using the string representation of `id` as the vector ID.
