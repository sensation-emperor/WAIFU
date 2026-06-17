import os
import asyncio
import json
import logging
import time
import psutil
import subprocess
import sys
import struct
from logging.handlers import RotatingFileHandler
import websockets

from db_manager import DBManager
from schemas import (
    HelloPayload, HeartbeatPayload, SpeechPayload,
    NotificationPayload, InterruptPayload, CommandPayload,
    AudioStartPayload, AudioEndPayload, ErrorPayload, HealthPayload
)
from brain_client import BrainClient
from tts_engine import TTSEngine
from vlm_engine import VLMEngine
from scheduler import Scheduler
from protocol_utils import normalize_command

try:
    import pygetwindow as gw
except ImportError:
    gw = None

# Load Config - global configuration settings dictionary
CONFIG = {}
config_path = "config.json"

# Load configuration parameters from local JSON file
def load_config():
    global CONFIG
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                CONFIG = json.load(f)
        except Exception as e:
            logger.error(f"Error loading config: {e}")
    return CONFIG

load_config()

# Check if current system time falls within defined quiet hours
def is_in_quiet_hours(config):
    if not config.get("quiet_hours_enabled", False):
        return False
    try:
        start_str = config.get("quiet_hours_start", "22:00")
        end_str = config.get("quiet_hours_end", "08:00")
        
        start_h, start_m = map(int, start_str.split(":"))
        end_h, end_m = map(int, end_str.split(":"))
        
        now = time.localtime()
        now_h, now_m = now.tm_hour, now.tm_min
        
        current_minutes = now_h * 60 + now_m
        start_minutes = start_h * 60 + start_m
        end_minutes = end_h * 60 + end_m
        
        if start_minutes <= end_minutes:
            return start_minutes <= current_minutes <= end_minutes
        else:
            return current_minutes >= start_minutes or current_minutes <= end_minutes
    except Exception as e:
        logger.error(f"Error checking quiet hours: {e}")
        return False

def check_focus_active(config, window_title):
    if not config.get("suppression_focus_enabled", False) or not window_title:
        return False
    focus_apps = config.get("focus_apps", ["Visual Studio Code", "VSCodium", "Android Studio", "IntelliJ IDEA", "Visual Studio"])
    for app in focus_apps:
        if app.lower() in window_title.lower():
            return True
    return False

def check_meeting_active(config, window_title):
    if not config.get("suppression_meeting_enabled", False) or not window_title:
        return False
    meeting_apps = config.get("meeting_apps", ["zoom", "teams", "discord", "meet", "webex", "slack"])
    for app in meeting_apps:
        if app.lower() in window_title.lower():
            return True
    return False

def is_coding_companion_active(config, window_title):
    if not window_title:
        return False
    if not config.get("coding_companion_enabled", True):
        return False
    focus_apps = config.get("focus_apps", ["Visual Studio Code", "VSCodium", "Android Studio", "IntelliJ IDEA", "Visual Studio"])
    for app in focus_apps:
        if app.lower() in window_title.lower():
            return True
    return False

# Configure logging to both console and file
file_handler = RotatingFileHandler("waifu_server.log", maxBytes=1024*1024, backupCount=3, encoding="utf-8")
stream_handler = logging.StreamHandler()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[file_handler, stream_handler]
)
logger = logging.getLogger("WaifuServer")

# Suppress the noisy "connection rejected (400 Bad Request)" spam from the websockets library
# These are caused by reconnect probes hitting the WS server with plain HTTP requests
logging.getLogger("websockets.server").setLevel(logging.ERROR)
logging.getLogger("websockets").setLevel(logging.ERROR)

# Initialize managers
db = None
brain = None
tts = None
vlm = None
scheduler = None
stop_event = None
active_websocket = None

# Session tracking
conversation_history = []
heartbeat_counter = 0
last_vlm_scan_time = 0
latest_visual_context = ""
active_window_title = ""
active_stream_id = 0
last_heartbeat_time = 0.0
active_speech_task = None

def get_active_window_info():
    if not gw:
        return ""
    try:
        active_window = gw.getActiveWindow()
        if active_window:
            return active_window.title
    except Exception as e:
        logger.error(f"Error getting active window: {e}")
    return ""

async def generate_proactive_response(prompt: str, request_id: str = None, session_id: str = "default_session"):
    """Callback for the scheduler or notifications to trigger an LLM generation proactively"""
    global active_websocket
    if active_websocket:
        try:
            config = load_config()
            if config.get("dnd_enabled", False):
                logger.info("Proactive response suppressed due to Do Not Disturb (DND) mode.")
                return
            if not request_id:
                request_id = f"server_proactive_{int(time.time())}"
            command = brain.generate_response(prompt, conversation_history, personality="tsundere")
            await send_response_and_audio(active_websocket, command, asyncio.Event(), response_id=request_id, session_id=session_id)
        except Exception as e:
            logger.error(f"Proactive generation failed: {e}")

async def monitor_active_window():
    global active_window_title
    while True:
        try:
            current_title = await asyncio.to_thread(get_active_window_info)
            if current_title and current_title != active_window_title:
                active_window_title = current_title
                logger.info(f"User switched active window to: '{active_window_title}'")
        except Exception:
            pass
        await asyncio.sleep(5)

# Send formatted JSON response envelope and stream synthesized audio binary chunks
async def send_response_and_audio(websocket, command: dict, cancel_event: asyncio.Event = None, response_id: str = None, session_id: str = "default_session"):
    """Sends JSON command response and streams synthesized audio chunks if text exists."""
    global active_stream_id, active_speech_task
    current_task = asyncio.current_task()
    if active_speech_task and active_speech_task != current_task and not active_speech_task.done():
        logger.info("Cancelling previous active speech streaming task to prevent overlap.")
        active_speech_task.cancel()
        await asyncio.sleep(0.01)
    active_speech_task = current_task
    
    if not response_id:
        response_id = f"resp_{int(time.time())}"

    # Normalize command to match schema
    normalized = normalize_command(command, response_id)

    db.log_event("command", normalized, session_id)
    logger.info(f"Sending command JSON: {normalized}")
    await websocket.send(json.dumps(normalized))

    # Stream synthesized TTS audio binary chunks if voice output text exists
    speech_text = normalized.get("text", "")
    if speech_text:
        voice_style = normalized.get("voice_style", "gentle")
        try:
            active_stream_id += 1
            current_stream = active_stream_id
            logger.info(f"Streaming audio chunks for text: '{speech_text}' (Stream ID: {current_stream})")
            
            # Send audio_start message
            audio_start_msg = {
                "type": "audio_start",
                "version": "1.0",
                "response_id": response_id,
                "stream_id": current_stream
            }
            await websocket.send(json.dumps(audio_start_msg))

            async for audio_chunk in tts.generate_speech_stream(speech_text, voice_style):
                if cancel_event and cancel_event.is_set():
                    logger.info(f"Speech stream {current_stream} interrupted by client!")
                    break
                # Prefix audio chunk with 4-byte big-endian stream_id
                prefixed_chunk = struct.pack(">I", current_stream) + audio_chunk
                await websocket.send(prefixed_chunk)
            
            # Send audio_end control message
            audio_end_msg = {
                "type": "audio_end",
                "version": "1.0",
                "response_id": response_id,
                "stream_id": current_stream
            }
            await websocket.send(json.dumps(audio_end_msg))
            logger.info(f"Finished audio stream {current_stream}.")
        except Exception as e:
            logger.error(f"Error streaming audio for response {response_id}: {e}")

async def handle_heartbeat(payload_dict: dict, websocket, cancel_event, session_id: str = "default_session") -> dict:
    """Processes heartbeat and returns command responses periodically query LLM if active."""
    global heartbeat_counter, last_vlm_scan_time, latest_visual_context
    try:
        heartbeat = HeartbeatPayload(**payload_dict)
    except Exception as e:
        logger.error(f"Heartbeat validation failed: {e}")
        err_payload = {
            "type": "error",
            "version": "1.0",
            "message": f"Heartbeat validation failed: {str(e)}"
        }
        await websocket.send(json.dumps(err_payload))
        return None

    # Send a heartbeat health/ack message back immediately
    health_payload = {
        "type": "health",
        "version": "1.0",
        "status": "ok",
        "llm": "ready" if brain else "offline",
        "tts": "ready" if tts else "offline",
        "vlm": vlm.status,
        "vlm_error": getattr(vlm, '_load_error', None) or ""
    }
    await websocket.send(json.dumps(health_payload))

    # Process VLM if frame is provided and VLM is ready
    camera_frame = payload_dict.get("camera_frame")
    if camera_frame and vlm.status == "ready":
        # Analysis throttle
        if time.time() - last_vlm_scan_time > 15:
            logger.info("VLM: Analyzing frame from heartbeat...")
            try:
                description = await asyncio.to_thread(vlm.describe_frame, camera_frame)
                if description:
                    latest_visual_context = description
                    last_vlm_scan_time = time.time()
                    logger.info(f"VLM Visual Context Updated: '{latest_visual_context}'")
            except Exception as e:
                logger.error(f"VLM processing failed: {e}")

    # Apply core nagging loop sleep rule: sleep when user is not present
    if not heartbeat.user_present and not heartbeat.face_present:
        logger.info("Heartbeat nagging check: User not available. Forcing Waifu sleep state.")
        return {
            "type": "command",
            "emotion": "sleeping",
            "voice_style": "whisper",
            "eye_anim": "sleep",
            "text": ""
        }

    # If user is present, trigger proactive idle remarks periodically
    heartbeat_counter += 1
    config = load_config()
    proactive_freq = config.get("proactive_frequency", 6)
    
    if proactive_freq <= 0:
        heartbeat_counter = 0
        return None
        
    # Apply suppression rules
    if config.get("dnd_enabled", False):
        logger.info("Heartbeat nagging check: Suppressed due to Do Not Disturb (DND) mode.")
        return None

    if is_in_quiet_hours(config):
        logger.info("Heartbeat nagging check: Suppressed due to quiet hours.")
        return None
        
    if check_meeting_active(config, active_window_title):
        logger.info(f"Heartbeat nagging check: Suppressed due to active meeting in '{active_window_title}'.")
        return None
        
    effective_freq = proactive_freq
    if check_focus_active(config, active_window_title):
        effective_freq = proactive_freq * 3
        logger.info(f"Focus Mode active. Reducing proactive frequency: normal={proactive_freq}, effective={effective_freq}.")

    if heartbeat_counter >= effective_freq:
        heartbeat_counter = 0
        
        # Only inject visual context if fresh (< 60 seconds)
        vlm_desc = latest_visual_context if (time.time() - last_vlm_scan_time < 60.0) else ""
        visual_inject = f", VLM Description: '{vlm_desc}'" if vlm_desc else ""
        desktop_inject = f", Active Windows App: '{active_window_title}'" if active_window_title else ""
        
        # Retrieve relevant user facts for proactive context
        query_text = f"User is {heartbeat.activity} in {active_window_title}"
        matching_facts = db.query_facts(query_text, n_results=2)
        facts_context = f" [User Facts Context: {' | '.join(matching_facts)}]" if matching_facts else ""

        if is_coding_companion_active(config, active_window_title):
            prompt = (
                f"The user is present. Current user activity: '{heartbeat.activity}'."
                f"{facts_context}{visual_inject}{desktop_inject}. "
                f"\n[SYSTEM: Coding Companion Mode Active] The user is currently programming (Active Window: '{active_window_title}'). "
                "Act as a cute, supportive, yet tsundere coding buddy / rubber-duck debugger. "
                "Say a brief, cute, one-sentence developer-oriented remark or gentle developer teasing related to this active coding environment."
            )
        else:
            prompt = (
                f"The user is present. Current user activity: '{heartbeat.activity}' (pose confidence: {heartbeat.pose_confidence:.2f}). "
                f"Face expression: '{heartbeat.expression}' (expression confidence: {heartbeat.expression_confidence:.2f}). "
                f"{facts_context}{visual_inject}{desktop_inject}. "
                f"Say a brief, cute, or encouraging one-sentence idle remark based on their activity."
            )
        logger.info(f"Triggering periodic idle remark prompt to LLM: '{prompt}'")
        personality = heartbeat.personality or "tsundere"
        llm_response = brain.generate_response(prompt, conversation_history, personality=personality)
        
        if llm_response.get("text"):
            conversation_history.append({
                "user": "[Status Update: User present]",
                "assistant": llm_response["text"]
            })
        return llm_response

    return None

async def handle_speech(payload_dict: dict, websocket, cancel_event, session_id: str = "default_session") -> None:
    """Processes speech input, queries LLM, sends command, and streams speech audio."""
    msg_id = payload_dict.get("msg_id", "unknown_speech")
    try:
        speech = SpeechPayload(**payload_dict)
    except Exception as e:
        logger.error(f"Speech validation failed: {e}")
        err_payload = {
            "type": "error",
            "version": "1.0",
            "message": f"Speech validation failed: {str(e)}"
        }
        await websocket.send(json.dumps(err_payload))
        return

    logger.info(f"Received speech transcript: '{speech.transcript}'")

    # RAG: Retrieve relevant long-term memory
    past_memories = db.query_memory(speech.transcript, n_results=2)
    memory_context = ""
    if past_memories:
        memory_context = " [Past Memory Context: " + " | ".join(past_memories) + "]"

    # RAG: Retrieve relevant user facts
    matching_facts = db.query_facts(speech.transcript, n_results=3)
    facts_context = ""
    if matching_facts:
        facts_context = " [User Facts Context: " + " | ".join(matching_facts) + "]"

    # Use fresh VLM context if recent (< 60s)
    vlm_desc = latest_visual_context if (time.time() - last_vlm_scan_time < 60.0) else ""
    visual_context_str = f" | Recent Visual Context: {vlm_desc}" if vlm_desc else ""

    config = load_config()
    coding_companion_guideline = ""
    if is_coding_companion_active(config, active_window_title):
        coding_companion_guideline = (
            f"\n[SYSTEM: Coding Companion Mode Active] The user is currently programming in their IDE (Active Window: '{active_window_title}'). "
            "Act as a cute, supportive, yet tsundere coding companion / rubber-duck debugger. "
            "Show awareness of their development activity in your response, offering encouragement or developer-themed teasing."
        )

    # Query local LLM brain
    prompt = f"User says: '{speech.transcript}'.{memory_context}{facts_context}{visual_context_str} Current context: expression={speech.expression}, activity={speech.activity}.{coding_companion_guideline}"
    personality = speech.personality or "tsundere"
    
    command = brain.generate_response(prompt, conversation_history, personality=personality)

    # If in quiet hours, override voice style to whisper
    config = load_config()
    if is_in_quiet_hours(config):
        logger.info("Quiet hours active. Overriding response voice_style to 'whisper'.")
        command["voice_style"] = "whisper"

    # Save to session history
    conversation_history.append({
        "user": speech.transcript,
        "assistant": command.get("text", "")
    })

    await send_response_and_audio(websocket, command, cancel_event, response_id=msg_id, session_id=session_id)

async def ws_handler(websocket, path):
    global active_websocket, last_heartbeat_time
    active_websocket = websocket
    client_address = websocket.remote_address
    logger.info(f"New client connection established from {client_address}")
    cancel_event = asyncio.Event()
    last_heartbeat_time = time.time()
    
    # Generate unique session ID for this connection
    current_session_id = f"session_{int(time.time())}"
    logger.info(f"Starting connection session ID: {current_session_id}")

    # 1. Require Protocol Handshake (Hello Message)
    try:
        hello_msg = await asyncio.wait_for(websocket.recv(), timeout=5.0)
        if isinstance(hello_msg, str):
            hello_data = json.loads(hello_msg)
            HelloPayload(**hello_data) # Validate schema
            version = hello_data.get("version", "")
            if version != "1.0":
                err = {"type": "error", "version": "1.0", "message": f"Protocol version mismatch. Server: 1.0, Client: {version}"}
                await websocket.send(json.dumps(err))
                await websocket.close(1002, "Version Mismatch")
                return
            logger.info(f"Handshake success with client: {hello_data.get('client_id')}")
        else:
            await websocket.close(1002, "Binary Handshake Invalid")
            return
    except asyncio.TimeoutError:
        logger.warning("Handshake timed out waiting for hello.")
        await websocket.close(1002, "Handshake Timeout")
        return
    except Exception as e:
        logger.error(f"Handshake error: {e}")
        err = {"type": "error", "version": "1.0", "message": f"Handshake failed: {str(e)}"}
        try:
            await websocket.send(json.dumps(err))
        except:
            pass
        await websocket.close(1002, "Handshake Error")
        return

    # 2. Heartbeat Timeout Monitoring Task
    async def monitor_heartbeat_timeout():
        while active_websocket == websocket:
            if time.time() - last_heartbeat_time > 15.0:
                logger.warning("No heartbeat received for 15 seconds. Timing out connection.")
                await websocket.close(1006, "Heartbeat Timeout")
                break
            await asyncio.sleep(2.0)

    timeout_monitor_task = asyncio.create_task(monitor_heartbeat_timeout())

    try:
        async for message in websocket:
            if isinstance(message, str):
                try:
                    data = json.loads(message)
                    msg_type = data.get("type", "")
                    db.log_event(msg_type or "unknown", data, current_session_id)
                    
                    if msg_type == "interrupt":
                        try:
                            InterruptPayload(**data)
                        except Exception as e:
                            logger.error(f"Interrupt validation failed: {e}")
                        logger.info("Received INTERRUPT signal. Halting TTS.")
                        cancel_event.set()
                        
                    elif msg_type == "heartbeat":
                        last_heartbeat_time = time.time() # Update heartbeat timer
                        response_payload = await handle_heartbeat(data, websocket, cancel_event, current_session_id)
                        if response_payload:
                            cancel_event.clear()
                            # Extract scheduled task if any
                            sched_task = response_payload.pop("schedule_task", None)
                            if sched_task and scheduler:
                                delay = sched_task.get("delay_seconds", 0)
                                msg = sched_task.get("message", "")
                                if delay > 0 and msg:
                                    scheduler.schedule_task(delay, msg)
                                    
                            asyncio.create_task(send_response_and_audio(websocket, response_payload, cancel_event, response_id=data.get("msg_id"), session_id=current_session_id))
                            
                    elif msg_type == "speech":
                        cancel_event.clear()
                        asyncio.create_task(handle_speech(data, websocket, cancel_event, current_session_id))
                        
                    elif msg_type == "notification":
                        try:
                            NotificationPayload(**data)
                        except Exception as e:
                            logger.error(f"Notification validation failed: {e}")
                        
                        config = load_config()
                        pkg_name = data.get("package_name", "")
                        allowlist_enabled = config.get("notification_allowlist_enabled", False)
                        allowlist = config.get("notification_allowlist", [])
                        
                        is_allowed = True
                        if allowlist_enabled:
                            is_allowed = False
                            if pkg_name:
                                for allowed_pkg in allowlist:
                                    if pkg_name.lower().startswith(allowed_pkg.lower()):
                                        is_allowed = True
                                        break
                                        
                        if config.get("dnd_enabled", False):
                            logger.info("Notification received but suppressed due to Do Not Disturb (DND) mode.")
                        elif not is_allowed:
                            logger.info(f"Notification from package '{pkg_name}' suppressed by allowlist.")
                        else:
                            cancel_event.clear()
                            title = data.get("title", "")
                            text = data.get("text", "")
                            if title or text:
                                logger.info(f"Received phone notification from {pkg_name}: {title} - {text}")
                                notification_prompt = f"[SYSTEM: Incoming Phone Notification] Title: '{title}', Text: '{text}'. React to this notification as if you just read it over my shoulder. Keep it brief."
                                asyncio.create_task(generate_proactive_response(notification_prompt, data.get("msg_id"), current_session_id))
                            
                    elif msg_type == "hello":
                        pass
                    else:
                        logger.warning(f"Unknown message type received: {msg_type}")
                        fallback = brain.get_fallback_response("Unknown command format.")
                        cancel_event.clear()
                        asyncio.create_task(send_response_and_audio(websocket, fallback, cancel_event, response_id=data.get("msg_id"), session_id=current_session_id))

                except json.JSONDecodeError:
                    logger.error("JSON decode error from client string frame.")
                    fallback = brain.get_fallback_response("Please send valid JSON.")
                    cancel_event.clear()
                    asyncio.create_task(send_response_and_audio(websocket, fallback, cancel_event, session_id=current_session_id))
            else:
                logger.warning(f"Received unexpected binary frame of size {len(message)} bytes.")

    except websockets.exceptions.ConnectionClosed as e:
        logger.info(f"Connection closed by client {client_address}: code={e.code}, reason={e.reason}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        # Bug Fix: Only clear active_websocket if it corresponds to the current socket connection closing
        if active_websocket == websocket:
            active_websocket = None
        cancel_event.set()
        timeout_monitor_task.cancel()
        
        # Compile session summary & extract user facts when client disconnects
        if conversation_history:
            logger.info("Connection closed. Generating session summary and extracting user facts...")
            try:
                # 1. Generate summary
                summary_prompt = (
                    "Summarize the key events, topics discussed, and user states from this conversation in one short sentence. "
                    "Write from the perspective of the waifu character."
                )
                raw_summary_payload = brain.generate_response(summary_prompt, conversation_history, personality=None)
                summary_text = raw_summary_payload.get("text", "")
                if summary_text:
                    logger.info(f"Generated Session Summary: '{summary_text}'")
                    db.save_session_summary(current_session_id, summary_text)

                # 2. Extract facts
                fact_extraction_prompt = (
                    "Extract new permanent facts about the user (preferences, names, habits, schedules, likes/dislikes, relationships) "
                    "disclosed in this conversation. Respond ONLY with a raw JSON list of strings (e.g. [\"User likes coffee\", \"User's name is Kaushan\"]). "
                    "If no new facts were discussed, respond with an empty list: []. Do not include any other text."
                )
                raw_facts_payload = brain.generate_response(fact_extraction_prompt, conversation_history, personality=None)
                facts_text = raw_facts_payload.get("text", "[]")
                
                # Parse JSON facts
                try:
                    if "```" in facts_text:
                        parts = facts_text.split("```")
                        if len(parts) >= 3:
                            facts_text = parts[1]
                            if facts_text.startswith("json"):
                                facts_text = facts_text[4:]
                    
                    facts_list = json.loads(facts_text.strip())
                    if isinstance(facts_list, list):
                        logger.info(f"Extracted {len(facts_list)} user facts.")
                        for fact in facts_list:
                            if isinstance(fact, str) and fact.strip():
                                db.add_user_fact(fact.strip(), current_session_id)
                except Exception as e:
                    logger.error(f"Failed to parse extracted facts JSON: {e}. Raw content: {facts_text}")

                conversation_history.clear()
            except Exception as summary_e:
                logger.error(f"Failed to process session end tasks: {summary_e}")

def shutdown():
    """Triggered by UI to gracefully stop the server."""
    global stop_event
    if stop_event:
        stop_event.set()
    else:
        logger.warning("shutdown() called before server was fully initialized.")

async def main():
    global db, brain, tts, vlm, scheduler, active_websocket, stop_event
    
    stop_event = asyncio.Event()

    db = DBManager()
    brain = BrainClient()
    tts = TTSEngine()
    scheduler = Scheduler()
    
    # Initialize VLM lazily if enabled
    vlm_enabled = CONFIG.get("vlm_enabled", False)
    vlm_model_id = CONFIG.get("vlm_model_id", "vikhyatk/moondream2")
    vlm = VLMEngine(vlm_enabled=vlm_enabled, model_id=vlm_model_id)

    # Launch Native C++ llama-server.exe
    logger.info("Starting Native C++ Llama Server Backend...")
    llama_process = None
    llama_log_file = None
    try:
        model_path = CONFIG.get("llm_model_path", r"C:\Users\kaush\.lmstudio\models\lmstudio-community\Qwen3-4B-GGUF\Qwen3-4B-Q4_K_M.gguf")
        llama_exe = os.path.join(os.getcwd(), CONFIG.get("llama_server_exe", "llama-server\\llama-server.exe"))
        llm_port = str(CONFIG.get("llm_port", 8080))
        # Keep log file open for the lifetime of the subprocess, not closed immediately
        llama_log_file = open("llama_server_stdout.log", "w", encoding="utf-8")
        llama_process = subprocess.Popen(
            [llama_exe, "-m", model_path, "-c", "4096", "-ngl", "99", "--port", llm_port],
            stdout=llama_log_file,
            stderr=subprocess.STDOUT
        )
        logger.info(f"Native Llama Server successfully started on port {llm_port}.")
    except Exception as e:
        logger.error(f"Failed to launch Native Llama Server: {e}")
        if llama_log_file:
            llama_log_file.close()
            llama_log_file = None

    # Launch GPT-SoVITS API Backend
    logger.info("Starting GPT-SoVITS API subprocess...")
    sovits_process = None
    sovits_log_file = None
    try:
        gpt_path = os.path.join(os.getcwd(), CONFIG.get("gpt_sovits_dir", "GPT-SoVITS"))
        python_exe = os.path.join(os.getcwd(), CONFIG.get("gpt_sovits_python", "GPT-SoVITS\\.venv\\Scripts\\python.exe"))
        if not os.path.exists(python_exe):
            python_exe = sys.executable
            
        # Keep log file open for the lifetime of the subprocess
        sovits_log_file = open("gpt_sovits_stdout.log", "w", encoding="utf-8")
        env_copy = os.environ.copy()
        env_copy["PYTHONUTF8"] = "1"
        env_copy["PYTHONIOENCODING"] = "utf-8"
        sovits_process = subprocess.Popen(
            [python_exe, "api_v2.py"],
            cwd=gpt_path,
            stdout=sovits_log_file,
            stderr=subprocess.STDOUT,
            env=env_copy
        )
        logger.info("GPT-SoVITS API started")
    except Exception as e:
        logger.error(f"Failed to launch GPT-SoVITS API: {e}")
        if sovits_log_file:
            sovits_log_file.close()
            sovits_log_file = None

    host = CONFIG.get("websocket_host", "0.0.0.0")
    port = CONFIG.get("websocket_port", 8765)
    logger.info(f"Starting WebSockets server on port {port}...")
    
    async with websockets.serve(ws_handler, host, port):
        logger.info("Server is up and waiting for the Android app to connect...")
        
        # Start background tasks
        monitor_task = asyncio.create_task(monitor_active_window())
        scheduler_task = asyncio.create_task(scheduler.run_loop(brain, generate_proactive_response))
        
        # Keep server alive until interrupted
        await stop_event.wait()
        monitor_task.cancel()
        scheduler.stop()
        scheduler_task.cancel()
        
        # Bug Fix: Terminate child processes first, wait for exit, then safely close log file handles
        if sovits_process:
            try:
                sovits_process.terminate()
                sovits_process.wait(timeout=2)
            except Exception: pass
            logger.info("GPT-SoVITS API terminated.")
            
        if llama_process:
            try:
                llama_process.terminate()
                llama_process.wait(timeout=2)
            except Exception: pass
            logger.info("Native Llama Server terminated.")

        if sovits_log_file:
            try: sovits_log_file.close()
            except Exception: pass
        if llama_log_file:
            try: llama_log_file.close()
            except Exception: pass

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server shutting down gracefully.")
