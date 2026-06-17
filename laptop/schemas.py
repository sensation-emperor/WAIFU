# Import the base configuration schema class from pydantic
from pydantic import BaseModel
# Import typing helpers to denote optional fields and lists of types
from typing import Optional, List

# Define validation schema for the initial protocol handshake 'hello' message
class HelloPayload(BaseModel):
    # Set the type string identifier for this message category
    type: str = "hello"
    # Set the protocol version string
    version: str = "1.0"
    # Store the unique identifier of the client app
    client_id: str
    # Store the timestamp when the handshake request was created
    timestamp: int

# Define validation schema for the periodic heartbeat event message
class HeartbeatPayload(BaseModel):
    # Set the type string identifier for heartbeats
    type: str = "heartbeat"
    # Set the protocol version string
    version: str = "1.0"
    # Store the unique message identifier for tracking
    msg_id: str
    # Boolean showing if a user is present in front of the device
    user_present: bool
    # Boolean showing if a face is detected in front of the camera
    face_present: bool
    # String describing the detected facial expression of the user
    expression: str
    # String describing the detected body pose of the user
    pose: str
    # String describing the current activity of the user (e.g. coding)
    activity: str
    # String describing light conditions (e.g. dark, bright)
    light: str
    # String showing state of microphone (e.g. listening, speaking)
    mic_state: str
    # Timestamp when the heartbeat packet was generated
    timestamp: int
    # Optional field setting the personality name to trigger (default: tsundere)
    personality: Optional[str] = "tsundere"
    # Confidence level score for face detection
    face_confidence: float = 0.0
    # Confidence level score for pose detection
    pose_confidence: float = 0.0
    # Confidence level score for expression detection
    expression_confidence: float = 0.0
    # Optional base64 encoded jpeg string of the camera frame
    camera_frame: Optional[str] = None

# Define validation schema for speech transcripts processed by the app
class SpeechPayload(BaseModel):
    # Set the type string identifier for speech transcripts
    type: str = "speech"
    # Set the protocol version string
    version: str = "1.0"
    # Store the unique message identifier for tracking
    msg_id: str
    # The transcribed text content spoken by the user
    transcript: str
    # Boolean showing if the user is present
    user_present: bool
    # String representing the user's facial expression
    expression: str
    # String representing the user's activity
    activity: str
    # Optional personality setting to override character responses
    personality: Optional[str] = "tsundere"
    # Timestamp when the speech packet was sent
    timestamp: int

# Define validation schema for incoming phone notifications forwarded to the server
class NotificationPayload(BaseModel):
    # Set the type string identifier for notifications
    type: str = "notification"
    # Set the protocol version string
    version: str = "1.0"
    # Store the unique message identifier for tracking
    msg_id: str
    # Title text of the notification
    title: str
    # Body text of the notification
    text: str
    # Optional package name of the app sending the notification
    package_name: Optional[str] = None
    # Timestamp when the notification was posted
    timestamp: int

# Define validation schema for the interrupt signal to halt speech synthesis
class InterruptPayload(BaseModel):
    # Set the type string identifier for interrupt
    type: str = "interrupt"
    # Set the protocol version string
    version: str = "1.0"
    # Store the unique message identifier for tracking
    msg_id: str
    # Timestamp when the interrupt was triggered
    timestamp: int

# Define validation schema for structured command responses sent from LLM to client
class CommandPayload(BaseModel):
    # Set the type string identifier for commands
    type: str = "command"
    # Set the protocol version string
    version: str = "1.0"
    # Response ID corresponding to the message that triggered this response
    response_id: str
    # The spoken speech text output for the waifu
    text: str
    # String selecting the avatar's expression (e.g. happy)
    emotion: str
    # Expression intensity value from 0.0 to 1.0
    intensity: float
    # Voice style timbre descriptor (e.g. gentle, whisper)
    voice_style: str
    # List of integer timestamps mapping pauses in speech
    pauses: List[int] = []
    # List of string identifiers for vocal sound effects
    sound_fx: List[str] = []
    # Eye animation state command
    eye_anim: str
    # Body state representation (e.g. idle_watch)
    body_state: str

# Define validation schema for the start signal of an audio streaming session
class AudioStartPayload(BaseModel):
    # Set the type string identifier for audio start
    type: str = "audio_start"
    # Set the protocol version string
    version: str = "1.0"
    # Response ID associated with the audio stream
    response_id: str
    # Stream identifier tracking current audio session
    stream_id: int

# Define validation schema for the end signal of an audio streaming session
class AudioEndPayload(BaseModel):
    # Set the type string identifier for audio end
    type: str = "audio_end"
    # Set the protocol version string
    version: str = "1.0"
    # Response ID associated with the audio stream
    response_id: str
    # Stream identifier tracking ended audio session
    stream_id: int

# Define validation schema for error reports sent to the client
class ErrorPayload(BaseModel):
    # Set type identifier
    type: str = "error"
    # Set version
    version: str = "1.0"
    # Message describing the error
    message: str

# Define validation schema for server health status messages
class HealthPayload(BaseModel):
    # Set type identifier
    type: str = "health"
    # Set version
    version: str = "1.0"
    # Status status (e.g. ok)
    status: str
    # LLM server status indicator
    llm: str
    # TTS engine status indicator
    tts: str
    # VLM engine status indicator
    vlm: str
