# Import the os module to verify and absolute configuration file paths
import os
# Import io to handle binary WAV file byte streams
import io
# Import re for regular expressions text manipulation
import re
# Import json module to parse parameters
import json
# Import asyncio to yield to the main thread and avoid loop blocking
import asyncio
# Import logging library to record synthesis status
import logging
# Import unicodedata to handle normalization
import unicodedata
# Import aiohttp library to query local GPT-SoVITS server asynchronously
import aiohttp
# Import librosa library to load and resample wave signals
import librosa
# Import numpy for numeric array scaling
import numpy as np

# Get the logger instance configured for the server
logger = logging.getLogger("WaifuServer")

# Class definition managing speech synthesis using local GPT-SoVITS subprocess
class TTSEngine:
    # Constructor mapping default endpoints, configuration properties, and reference audio
    def __init__(self):
        # Target sample rate used by the Android Whisper/AudioTrack engine
        self.sample_rate = 16000
        
        # Load config properties
        config_path = "config.json"
        config = {}
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)

        # Set local endpoint URL for GPT-SoVITS
        self.api_url = config.get("gpt_sovits_url", "http://127.0.0.1:9880/tts")
        # Set reference audio path used for cloning speaker timbre
        ref_path = config.get("reference_audio_path", r"reference_audio.wav")
        # Resolve absolute path for reference audio
        if not os.path.isabs(ref_path):
            if os.path.exists(ref_path):
                self.ref_audio_path = os.path.abspath(ref_path)
            else:
                parent_path = os.path.join("..", ref_path)
                if os.path.exists(parent_path):
                    self.ref_audio_path = os.path.abspath(parent_path)
                else:
                    self.ref_audio_path = os.path.abspath(ref_path)
        else:
            self.ref_audio_path = ref_path
        # Load reference audio transcription text
        self.prompt_text = config.get("prompt_text", "Hello there~")
        # Load reference audio language setting
        self.prompt_lang = config.get("prompt_lang", "en")
        # Set spoken text language setting
        self.text_lang = "en"
        
        # Log initialization parameters
        logger.info(f"TTSEngine initialized. API URL: {self.api_url}, Ref audio: {self.ref_audio_path}")

    # Static helper method sanitizing Unicode characters to be compatible with GPT-SoVITS
    @staticmethod
    def _sanitize_text(text: str) -> str:
        """
        Produce a clean ASCII-safe string for GPT-SoVITS while keeping
        important punctuation (apostrophes, quotation marks, hyphens, etc.).
        """
        # Normalize text to NFKC form (e.g. converting full-width characters to standard ones)
        text = unicodedata.normalize("NFKC", text)

        # Map smart quotes and curly typographics to standard ASCII analogs
        replacements = {
            "\u2018": "'",  # LEFT SINGLE QUOTATION MARK
            "\u2019": "'",  # RIGHT SINGLE QUOTATION MARK (most common apostrophe)
            "\u201a": "'",  # SINGLE LOW-9 QUOTATION MARK
            "\u201b": "'",  # SINGLE HIGH REVERSED QUOTATION MARK
            "\u201c": '"',  # LEFT DOUBLE QUOTATION MARK
            "\u201d": '"',  # RIGHT DOUBLE QUOTATION MARK
            "\u201e": '"',  # DOUBLE LOW-9 QUOTATION MARK
            "\u2013": "-",  # EN DASH
            "\u2014": " - ",  # EM DASH
            "\u2026": "...",  # ELLIPSIS
            "\u00b7": "-",  # MIDDLE DOT
        }
        # Run string replacement
        for src, dst in replacements.items():
            text = text.replace(src, dst)

        # Build list containing only permitted characters
        cleaned = []
        for ch in text:
            cat = unicodedata.category(ch)
            # Allow Letters (L), Numbers (N), Punctuation (P), Separators (Z), Marks (M)
            if cat.startswith(("L", "N", "P", "Z", "M")):
                cleaned.append(ch)

        # Collapse multiple spaces into a single space and strip borders
        result = re.sub(r"\s+", " ", "".join(cleaned)).strip()
        return result

    # Asynchronous generator yielding raw PCM binary audio chunks computed from text input
    async def generate_speech_stream(self, text: str, voice_style: str = "gentle"):
        """
        Sends text to the local GPT-SoVITS API via POST, receives a WAV file,
        and streams PCM 16kHz audio chunks.
        """
        # Sanitize text
        safe_text = self._sanitize_text(text)
        # Skip synthesis if string is empty
        if not safe_text:
            logger.warning("TTS: Text was empty after sanitization. Skipping synthesis.")
            return
        if safe_text != text:
            logger.debug(f"TTS text sanitized: '{text}' -> '{safe_text}'")

        logger.info(f"Synthesizing speech via GPT-SoVITS API: '{safe_text}'")
        
        try:
            # Formulate POST request JSON body payload
            payload = {
                "text": safe_text,
                "text_lang": self.text_lang,
                "ref_audio_path": self.ref_audio_path,
                "prompt_text": self.prompt_text,
                "prompt_lang": self.prompt_lang,
                "media_type": "wav",
                "streaming_mode": False,
            }
            
            # Configure maximum network request timeout of 60 seconds
            timeout = aiohttp.ClientTimeout(total=60)
            # Establish client HTTP session
            async with aiohttp.ClientSession(timeout=timeout) as session:
                # Query local endpoint using POST
                async with session.post(self.api_url, json=payload) as response:
                    # Check status code
                    if response.status != 200:
                        logger.error(f"GPT-SoVITS API returned error: {response.status}")
                        try:
                            # Read error response body
                            error_text = await response.text()
                            logger.error(f"GPT-SoVITS error response body: {error_text}")
                        except Exception:
                            pass
                        return
                    
                    # Read binary WAV payload
                    audio_data = await response.read()

            # Skip decoding if returned data is empty
            if not audio_data:
                logger.warning("GPT-SoVITS returned empty response body.")
                return

            # Decode wave file to 16kHz PCM array in background executor thread
            pcm_data = await asyncio.to_thread(self._process_wav_to_pcm, audio_data)
            
            if pcm_data is None or len(pcm_data) == 0:
                logger.warning("GPT-SoVITS returned empty audio data after decoding.")
                return

            # Yield chunks of 4096 bytes to avoid websocket saturation
            chunk_size = 4096
            raw_pcm = pcm_data.tobytes()
            for i in range(0, len(raw_pcm), chunk_size):
                yield raw_pcm[i:i+chunk_size]
                # Small pause to yield control to event loop
                await asyncio.sleep(0.005)

        # Log typical connection or timeout errors
        except aiohttp.ClientConnectorError as e:
            logger.error(f"GPT-SoVITS API connection failed (is it running?): {e}")
        except asyncio.TimeoutError:
            logger.error("GPT-SoVITS API request timed out after 60 seconds.")
        except Exception as e:
            logger.error(f"Failed to generate GPT-SoVITS speech: {e}", exc_info=True)

    # Decode WAV format bytes to 16-bit 16kHz PCM numpy array
    def _process_wav_to_pcm(self, wav_bytes: bytes) -> np.ndarray:
        try:
            # Load wave stream using librosa library
            waveform, sr = librosa.load(io.BytesIO(wav_bytes), sr=None, mono=True)
            
            # Resample waveform if sample rate differs from target (16000Hz)
            if sr != self.sample_rate:
                logger.debug(f"Resampling audio from {sr}Hz to {self.sample_rate}Hz")
                waveform = librosa.resample(waveform, orig_sr=sr, target_sr=self.sample_rate)
            
            # Normalize audio waveform
            if waveform.max() > 0:
                waveform = librosa.util.normalize(waveform)
            # Convert float samples (-1.0 to 1.0) to 16-bit signed integers (-32768 to 32767)
            pcm_data = (waveform * 32767).astype(np.int16)
            return pcm_data
        except Exception as e:
            # Log array processing errors
            logger.error(f"Error processing WAV bytes to PCM: {e}", exc_info=True)
            return np.array([], dtype=np.int16)
