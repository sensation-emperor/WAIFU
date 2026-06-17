# Import regular expression library for parsing JSON out of text
import re
# Import JSON parsing library for processing responses and settings
import json
# Import the logging library to handle server output log messages
import logging
# Import the OpenAI client from openai library to interact with llama-server
from openai import OpenAI
# Import the os library to check file path availability
import os

# Obtain the logger instance configured globally for the Waifu Server
logger = logging.getLogger("WaifuServer")

# Class definition that encapsulates communication with the local LLM brain
class BrainClient:
    # Initialize the client by setting up port endpoints and OpenAI wrapper
    def __init__(self, base_url=None, api_key="llama.cpp"):
        # Initialise dictionary to hold config properties
        config = {}
        # Path to local configuration JSON file
        config_path = "config.json"
        # If configuration file exists, read port numbers
        if os.path.exists(config_path):
            # Open the config file in read mode with UTF-8 encoding
            with open(config_path, "r", encoding="utf-8") as f:
                # Load configuration dictionary
                config = json.load(f)
                
        # If no custom URL is provided, formulate default endpoint with local port
        if base_url is None:
            # Retrieve port from config, falling back to 8080 if not defined
            port = config.get("llm_port", 8080)
            # Create standard OpenAI-compatible base URL for llama-server
            base_url = f"http://127.0.0.1:{port}/v1"
            
        # Initialize the OpenAI client pointing to the native llama-server
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        # Store model name representation for API compatibility
        self.model_name = "qwen3-4b" # Handled automatically by llama-server
        # Define strict system instructions forcing the LLM to output a JSON envelope
        self.system_prompt = """You are an eyes-only interactive AI waifu avatar running on a local device stack.
Your outputs drive the physical phone UI and avatar expressions.
You MUST respond ONLY with a single raw valid JSON object. Do NOT wrap it in ```json blocks, do NOT add extra text outside the JSON.
Your JSON response MUST strictly follow this schema:
{
  "text": "The spoken words in English",
  "emotion": "Choose one from: neutral, soft_happy, curious, sleeping, confused, gasp",
  "intensity": 0.0 to 1.0 (float representing expression strength),
  "voice_style": "Timbre style descriptor: gentle, soft_playful, whisper, neutral",
  "pauses": [integer list of millisecond pause points in speech, e.g. [180, 420]],
  "sound_fx": [list of vocal sound effects: "tiny_sigh", "soft_breath", "giggle", or empty list],
  "eye_anim": "Choose one from: normal_look, slow_blink, wide_blink, sleep, tilt, happy_squint, surprised_wide, angry_glare, sad_droop, wink, heart_eyes, star_eyes, dizzy",
  "body_state": "Choose one from: idle_watch, dormant",
  "schedule_task": {"delay_seconds": 3600, "message": "Time to stretch!"} // Optional. Use to proactively schedule a background task. Omit or set to null if no task needs scheduling.
}
"""

    # Load character personality configurations from personalities.json or fall back to defaults
    def load_personalities(self) -> dict:
        # Define path to personalities configuration file
        personalities_path = "personalities.json"
        # If file exists, try reading custom personality definitions
        if os.path.exists(personalities_path):
            try:
                # Open the JSON personalities file
                with open(personalities_path, "r", encoding="utf-8") as f:
                    # Return parsed JSON dictionary mapping personality name to prompt text
                    return json.load(f)
            # Catch exceptions to prevent crashing on corrupt JSON
            except Exception as e:
                # Log the exception error details
                logger.error(f"Error loading personalities: {e}")
        # Default fallback personalities definitions
        return {
            "tsundere": "You are a Tsundere character. You act cold, harsh, and easily annoyed on the outside (often calling the user 'Baka!' or saying 'It's not like I care!'), but you secretly care deeply about the user. Your responses should reflect this tsutsun behavior mixed with dere-dere care.",
            "kuudere": "You are a Kuudere character. You are cool, quiet, analytical, and seemingly emotionless. You speak in a concise, calm, and dry manner. You show your affection through small, logical, and practical expressions of care.",
            "dandere": "You are a Dandere character. You are extremely shy, quiet, and antisocial. You want to be close to the user but are easily flustered and embarrassed. Use expressions of hesitation like 'U-um...', 'Ah...', or stuttering to convey your shyness.",
            "yandere": "You are a Yandere character. You are sweet, highly affectionate, and completely devoted to the user, but you have an intense, dark, obsessive, and possessive side. You will do anything to keep the user for yourself. Remember: keep it playful, safe, and consensual—no real harm or violence.",
            "custom": "Define your custom personality prompt here!"
        }

    # Generate a chat completion response from the local LLM using context and current system prompts
    def generate_response(self, prompt: str, history: list = None, personality: str = "tsundere") -> dict:
        # Initialize memory context to inject RAG search elements
        memory_context = ""
        # Only fetch database memory for conversational prompts
        if personality is not None:
            try:
                # Import DBManager dynamically to retrieve chat records
                from db_manager import DBManager
                # Instantiate DBManager
                db = DBManager()
                # Get the 3 most recent session summaries
                summaries = db.get_recent_summaries(limit=3)
                # If summaries exist, format a text block to inject into the system prompt
                if summaries:
                    # Set up memory section title
                    memory_context = "\n\n# HISTORIC CONTEXT / MEMORIES FROM PAST SESSIONS:\n"
                    # Add summaries as list items
                    for idx, s in enumerate(summaries):
                        memory_context += f"- Past Session {idx+1} Summary: {s['summary']}\n"
            # Log any retrieval errors without interrupting generation
            except Exception as e:
                logger.error(f"Error retrieving memory summaries: {e}")

        # Initialize config dictionary
        config = {}
        # Initialize empty custom system prefix
        custom_prefix = ""
        # Initialize empty override personality option
        override_p = ""
        # Set default behavior intensity styling
        intensity_style = "playful"
        try:
            # Read configuration properties from config.json
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    config = json.load(f)
                    # Get prefix prompt
                    custom_prefix = config.get("prefix_prompt", "")
                    if custom_prefix:
                        # Append spacing newlines
                        custom_prefix = custom_prefix + "\n\n"
                    # Get user override personality option
                    override_p = config.get("personality", "")
                    # Get behavioral intensity style
                    intensity_style = config.get("behavior_intensity", "playful")
        # Log config errors
        except Exception as e:
            logger.error(f"Error reading config.json: {e}")

        # Choose the active personality style prioritizing overrides
        p_style = override_p.lower() if (override_p and personality is not None) else (personality.lower() if personality else "tsundere")
        
        # Load the prompt mapping for the active personality
        personalities = self.load_personalities()
        # Retrieve active prompt or default to tsundere
        p_prompt = personalities.get(p_style, personalities.get("tsundere", ""))

        # System prompt layer
        protocol_layer = self.system_prompt
        
        # Safety guidelines prompt layer
        safety_layer = (
            "\n# SAFETY & BOUNDARIES:\n"
            "- Do not output self-harm, violent threats, or stalker-like behaviors.\n"
            "- ACCESSING/Teasing must remain playful. Follow PG-13 guidelines.\n"
        )
        
        # Character personality prompt layer
        personality_layer = f"\n# CHARACTER PERSONALITY ({p_style.upper()}):\n{p_prompt}\n"
        
        # Behavior intensity guidelines prompt layer mapping
        intensity_style_lower = intensity_style.lower()
        intensity_guidelines = {
            "calm": "- Tone: Speak softly, use relaxed/gentle words, minimal exclamations. Keep responses calm and peaceful.",
            "playful": "- Tone: Cheerful, lighthearted, tease the user, use vocal sound effects (like giggle, sigh) and playful expressions.",
            "energetic": "- Tone: Highly enthusiastic, high spirit, use bright adjectives, express high interest in user's activities with exclamation points.",
            "quiet": "- Tone: Reserved, speak only when necessary, short answers, low vocal volume style."
        }.get(intensity_style_lower, "- Tone: Normal balanced style.")
        intensity_layer = f"\n# BEHAVIOR INTENSITY: {intensity_style.upper()}\n{intensity_guidelines}\n"
        
        # Memory prompt layer injection
        memory_layer = ""
        if memory_context:
            memory_layer = memory_context

        # Combine all prompt layers into a single cohesive system instructions block
        combined_prompt = f"{custom_prefix}{protocol_layer}{safety_layer}{personality_layer}{intensity_layer}{memory_layer}"

        # Initialize message history list starting with combined system prompt
        messages = [
            {"role": "system", "content": combined_prompt}
        ]
        
        # Append up to last 6 chat exchanges to conserve context window
        if history:
            for h in history[-6:]:
                messages.append({"role": "user", "content": h.get("user", "")})
                messages.append({"role": "assistant", "content": h.get("assistant", "")})

        # Append current user prompt to messages list
        messages.append({"role": "user", "content": prompt})

        try:
            # Log backend request
            logger.info("Querying Native C++ llama-server backend...")
            # Query llama-server endpoint using OpenAI chat completions compatibility layer
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
                extra_body={"cache_prompt": True},  # llama.cpp specific - speeds up repeated system prompts
                timeout=30.0
            )
            # If choices is empty, return fallback
            if not response.choices:
                logger.error("LLM response contained no choices.")
                return self.get_fallback_response("Hmm... I got an empty response from my brain.")
            # Extract generated content text
            raw_content = response.choices[0].message.content
            # If text is None, return fallback
            if raw_content is None:
                logger.error("LLM response content was None.")
                return self.get_fallback_response("My thoughts are scrambled right now...")
            # Clean outer whitespaces
            raw_content = raw_content.strip()
            # Log debug output
            logger.debug(f"Native llama.cpp raw response: '{raw_content}'")
            # Parse extracted raw text as JSON object
            return self.parse_json_response(raw_content)
        # Handle exceptions gracefully
        except Exception as e:
            logger.warning(f"Error calling Native llama-server: {type(e).__name__}: {e}")
            return self.get_fallback_response("Sorry, my brain server connection is experiencing lag.")

    # Parse output text string and extract valid JSON parameters
    def parse_json_response(self, text: str) -> dict:
        """Parses the generated response, extracting JSON with regex if needed."""
        # Clean whitespaces
        stripped = text.strip()
        # Remove markdown code block wrappers (```json ... ```) if present
        if stripped.startswith("```"):
            lines = stripped.split("\n")
            stripped = "\n".join(lines[1:-1]).strip()
        
        try:
            # Attempt direct JSON load parsing
            return json.loads(stripped)
        except json.JSONDecodeError:
            # Log warning about JSON parsing failure
            logger.warning("Direct JSON parsing failed. Attempting regex extraction.")
            # Use non-greedy regex match to find first valid JSON construct
            match = re.search(r"(\{.*?\})", stripped, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass
            # Greedy regex match as a final recovery resort
            match = re.search(r"(\{.*\})", stripped, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass
            
            # Log error details if all JSON extraction attempts failed
            logger.error(f"Failed to extract valid JSON from LLM output: '{text}'")
            # Return safe default fallback
            return self.get_fallback_response("Mmm... I had a glitch processing that.")

    # Formulate a safe fallback response matching JSON parameters
    def get_fallback_response(self, text: str) -> dict:
        """Provides a safe, schema-compliant fallback response."""
        return {
            "text": text,
            "emotion": "confused",
            "intensity": 0.5,
            "voice_style": "neutral",
            "pauses": [],
            "sound_fx": [],
            "eye_anim": "tilt",
            "body_state": "idle_watch"
        }
