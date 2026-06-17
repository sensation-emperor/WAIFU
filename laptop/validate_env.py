# Import the os library to check directory existence
import os
# Import system parameters library to verify python version
import sys
# Import json to validate configuration settings files
import json
# Import sqlite3 module to test database connection health
import sqlite3
# Import logging library to record health checks status
import logging

# Configure local logging formatting
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
# Get logger instance
logger = logging.getLogger("EnvValidation")

# Perform diagnostic checks on packages, file directories, configurations, and hardware ports
def run_checks():
    logger.info("=== Starting Environment Validation Diagnostic ===")
    
    # Counter recording total validation failures
    errors = 0
    
    # 1. Python version check
    python_ver = sys.version_info
    logger.info(f"Python version: {python_ver.major}.{python_ver.minor}.{python_ver.micro}")
    if python_ver.major < 3 or (python_ver.major == 3 and python_ver.minor < 10):
        logger.error("Required Python version is 3.10+. Python version is too old!")
        errors += 1
    else:
        logger.info("Python version check: PASS")

    # 2. Package imports check
    required_packages = [
        ("websockets", "websockets"),
        ("pydantic", "pydantic"),
        ("openai", "openai"),
        ("requests", "requests"),
        ("librosa", "librosa"),
        ("soundfile", "soundfile"),
        ("chromadb", "chromadb"),
        ("sentence_transformers", "sentence_transformers"),
        ("customtkinter", "customtkinter")
    ]
    
    logger.info("Verifying required Python libraries...")
    for pkg_name, import_name in required_packages:
        try:
            # Dynamically import library to test presence
            __import__(import_name)
            logger.info(f" - Library '{pkg_name}': INSTALLED")
        except ImportError:
            logger.error(f" - Library '{pkg_name}': MISSING (Install using: pip install {pkg_name})")
            errors += 1

    # 3. config.json check
    config_path = "config.json"
    if not os.path.exists(config_path):
        config_path = os.path.join("laptop", "config.json")
        if not os.path.exists(config_path):
            config_path = "../config.json"
            if not os.path.exists(config_path):
                logger.error("Configuration file 'config.json' not found! Create one from 'config.json.template'")
                return 1

    logger.info(f"Found config at: '{os.path.abspath(config_path)}'")
    config = {}
    try:
        # Verify JSON formatting of config.json
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        logger.info("Config JSON format check: PASS")
    except Exception as e:
        logger.error(f"Failed to parse config.json: {e}")
        errors += 1
        return 1

    # 4. GGUF Model Path Check
    llm_path = config.get("llm_model_path", "")
    if not llm_path:
        logger.error("Config key 'llm_model_path' is missing or empty!")
        errors += 1
    else:
        # Check if the GGUF LLM model file exists at the specified path
        if os.path.exists(llm_path):
            logger.info(f"LLM GGUF model file found: '{os.path.abspath(llm_path)}'")
        else:
            logger.error(f"LLM GGUF model file not found at: '{llm_path}'")
            errors += 1

    # 5. llama-server.exe Check
    llama_exe = config.get("llama_server_exe", "")
    if not llama_exe:
        logger.error("Config key 'llama_server_exe' is missing or empty!")
        errors += 1
    else:
        resolved_exe = llama_exe
        if not os.path.isabs(llama_exe):
            resolved_exe = os.path.abspath(llama_exe)
            if not os.path.exists(resolved_exe):
                resolved_exe = os.path.abspath(os.path.join("laptop", llama_exe))
                if not os.path.exists(resolved_exe):
                    resolved_exe = os.path.abspath(os.path.join("..", llama_exe))
                    
        # Verify executable existence
        if os.path.exists(resolved_exe):
            logger.info(f"llama-server executable found: '{resolved_exe}'")
        else:
            logger.error(f"llama-server executable not found at: '{llama_exe}'")
            errors += 1

    # 6. reference_audio.wav Check
    ref_audio = config.get("reference_audio_path", "")
    if not ref_audio:
        logger.error("Config key 'reference_audio_path' is missing or empty!")
        errors += 1
    else:
        resolved_audio = ref_audio
        if not os.path.isabs(ref_audio):
            resolved_audio = os.path.abspath(ref_audio)
            if not os.path.exists(resolved_audio):
                resolved_audio = os.path.abspath(os.path.join("laptop", ref_audio))
                if not os.path.exists(resolved_audio):
                    resolved_audio = os.path.abspath(os.path.join("..", ref_audio))
                    
        # Verify WAV reference audio file
        if os.path.exists(resolved_audio):
            logger.info(f"Reference audio file found: '{resolved_audio}'")
        else:
            logger.error(f"Reference audio file not found at: '{ref_audio}'")
            errors += 1

    # 7. Database Checks
    db_path = "waifu_memory.db"
    if not os.path.exists(db_path):
        db_path = os.path.join("laptop", "waifu_memory.db")
        if not os.path.exists(db_path):
            db_path = "../waifu_memory.db"
            
    # Verify sqlite DB connection status
    if os.path.exists(db_path):
        try:
            with sqlite3.connect(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
            logger.info(f"SQLite Database: ONLINE (Found tables: {[t[0] for t in tables]})")
        except Exception as e:
            logger.error(f"SQLite Database check failed: {e}")
            errors += 1
    else:
        logger.warning("SQLite Database: OFFLINE (waifu_memory.db does not exist yet; will be created on server boot).")

    # 8. Chroma check
    chroma_dir = "chroma_db"
    if not os.path.exists(chroma_dir):
        chroma_dir = os.path.join("laptop", "chroma_db")
        if not os.path.exists(chroma_dir):
            chroma_dir = "../chroma_db"
            
    # Verify vector DB folder existence
    if os.path.exists(chroma_dir):
        logger.info(f"Chroma Vector DB: ONLINE (Found directory: '{os.path.abspath(chroma_dir)}')")
    else:
        logger.warning("Chroma Vector DB: OFFLINE (chroma_db directory does not exist yet; will be created on server boot).")

    logger.info("==================================================")
    # Return 1 if check errors were found
    if errors > 0:
        logger.error(f"ENVIRONMENT VALIDATION FAILED: Found {errors} issue(s) that need correction.")
        return 1
    else:
        logger.info("ENVIRONMENT VALIDATION PASSED: All requirements are successfully met!")
        return 0

if __name__ == "__main__":
    # Terminate script execution returning diagnostics status code
    sys.exit(run_checks())
