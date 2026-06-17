import asyncio
import time
import os
from tts_engine import TTSEngine

async def test():
    print("Initializing TTSEngine...")
    engine = TTSEngine()
    print(f"API URL: {engine.api_url}")
    print(f"Reference Audio: {engine.ref_audio_path}")
    print(f"Prompt Text: {engine.prompt_text}")
    
    if not os.path.exists(engine.ref_audio_path):
        print(f"ERROR: Reference audio file does not exist at {engine.ref_audio_path}")
        return

    text = "Hello, this is a test of the local speech synthesis system."
    print(f"Generating audio for: '{text}'")
    
    start_time = time.time()
    chunks = []
    try:
        async for chunk in engine.generate_speech_stream(text, "gentle"):
            chunks.append(chunk)
    except Exception as e:
        print(f"Exception during generation: {e}")
        
    duration = time.time() - start_time
    total_bytes = sum(len(c) for c in chunks)
    print(f"Completed in {duration:.3f} seconds.")
    print(f"Received {len(chunks)} chunks, total bytes: {total_bytes}")
    
    if total_bytes > 0:
        output_file = "test_output.pcm"
        with open(output_file, "wb") as f:
            for chunk in chunks:
                f.write(chunk)
        print(f"Saved generated raw PCM (16kHz, 16-bit Mono) to {output_file}")
    else:
        print("ERROR: No audio data received!")

if __name__ == "__main__":
    asyncio.run(test())
