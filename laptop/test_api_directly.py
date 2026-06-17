import requests
import json
import os

url = "http://127.0.0.1:9880/tts"
params = {
    "text": "Hello, this is a test.",
    "text_lang": "en",
    "ref_audio_path": r"C:\Users\kaush\Downloads\Projects\WAIFU\reference_audio.wav",
    "prompt_text": "Hello there~ It's a beautiful day, isn't it?",
    "prompt_lang": "en"
}

print("Sending request to GPT-SoVITS API...")
try:
    response = requests.get(url, params=params, timeout=60)
    print(f"Status Code: {response.status_code}")
    print("Response Headers:")
    for k, v in response.headers.items():
        print(f"  {k}: {v}")
    
    content = response.content
    print(f"Response body size: {len(content)} bytes")
    if len(content) > 0:
        print("First 100 bytes of response:")
        print(content[:100])
        
        # Save to raw_response.wav
        with open("raw_response.wav", "wb") as f:
            f.write(content)
        print("Saved response to raw_response.wav")
except Exception as e:
    print(f"Error calling API: {e}")
