import asyncio
import logging
from brain_client import BrainClient
from tts_engine import TTSEngine
import subprocess
import os
import sys
import time
import requests

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("TestPipeline")

async def test_native_pipeline():
    logger.info("=== 1. Booting Native llama-server.exe ===")
    model_path = r"C:\Users\kaush\.lmstudio\models\lmstudio-community\Qwen3-4B-GGUF\Qwen3-4B-Q4_K_M.gguf"
    llama_exe = os.path.join(os.getcwd(), "llama-server", "llama-server.exe")
    
    if not os.path.exists(llama_exe):
        logger.error(f"Native binary not found at {llama_exe}")
        return

    llama_process = subprocess.Popen(
        [llama_exe, "-m", model_path, "-c", "4096", "-ngl", "99", "--port", "8080"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    logger.info("Waiting 10 seconds for native server to load the model into VRAM...")
    await asyncio.sleep(10)
    
    brain = BrainClient()
    logger.info("Generating response natively...")
    
    start = time.time()
    response = brain.generate_response("Hi there! How are you today?")
    elapsed = time.time() - start
    
    response_text = response.get("text", "")
    logger.info(f"LLM Response ({elapsed:.2f}s): {response_text}")

    logger.info("=== 2. Testing GPT-SoVITS TTS API ===")
    gpt_path = os.path.join(os.getcwd(), "GPT-SoVITS")
    python_exe = os.path.join(gpt_path, ".venv", "Scripts", "python.exe")
    
    sovits_process = subprocess.Popen(
        [python_exe, "api_v2.py"],
        cwd=gpt_path,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    logger.info("Waiting 25 seconds for GPT-SoVITS API to load models and spin up...")
    await asyncio.sleep(25)
    
    tts = TTSEngine()
    logger.info(f"Synthesizing speech for: '{response_text}'")
    chunks_received = 0
    total_bytes = 0
    
    async for chunk in tts.generate_speech_stream(response_text):
        chunks_received += 1
        total_bytes += len(chunk)
        
    logger.info(f"Received {chunks_received} PCM audio chunks. Total audio bytes: {total_bytes}")
    
    if chunks_received > 0:
        logger.info("SUCCESS: The unified pipeline is working natively!")
    else:
        logger.error("FAILED: Did not receive streaming audio chunks from GPT-SoVITS.")
        
    llama_process.terminate()
    sovits_process.terminate()

if __name__ == "__main__":
    asyncio.run(test_native_pipeline())
