# WebSocket API Reference

The communication between the Android Frontend and the Laptop Backend runs over WebSockets on port `8765`. This document describes the exact protocol payloads, JSON schemas (validated by Pydantic on the backend), and Kotlin models (parsed on the phone).

---

## 1. Connection Lifecycle & Handshake

### Client Hello Handshake (`HelloPayload`)
Immediately upon establishing a WebSocket connection, the client must send a handshake payload. The server validates the version and client ID.
- **Pydantic Schema**: `HelloPayload`
- **Fields**:
  - `type` (string, constant `"hello"`)
  - `version` (string, constant `"1.0"`)
  - `client_id` (string, e.g., `"android_phone"`)
  - `timestamp` (integer epoch ms, e.g. `1781682294000`)

```json
{
  "type": "hello",
  "version": "1.0",
  "client_id": "android_phone",
  "timestamp": 1781682294000
}
```

### Client Heartbeat Telemetry (`HeartbeatPayload`)
The client transmits a telemetry heartbeat every 5 seconds. This updates the server on the user's presence, activity, lighting, and facial expression.
- **Pydantic Schema**: `HeartbeatPayload`
- **Fields**:
  - `type` (string, constant `"heartbeat"`)
  - `version` (string, constant `"1.0"`)
  - `msg_id` (string UUID)
  - `user_present` (boolean)
  - `face_present` (boolean)
  - `expression` (string: `"neutral"`, `"happy"`, `"confused"`, `"wink"`)
  - `pose` (string: `"sitting"`, `"standing"`)
  - `activity` (string: `"coding"`, `"looking at phone"`, `"focused"`, `"idle"`)
  - `light` (string: `"dark"`, `"low"`, `"indoor"`, `"bright"`)
  - `mic_state` (string: `"idle"`, `"listening"`, `"speaking"`, `"transcribing"`)
  - `timestamp` (integer epoch ms)
  - `personality` (optional string, default `"tsundere"`)
  - `face_confidence` (float, default `0.0`)
  - `pose_confidence` (float, default `0.0`)
  - `expression_confidence` (float, default `0.0`)
  - `camera_frame` (optional base64 encoded JPEG string for VLM analysis)

```json
{
  "type": "heartbeat",
  "version": "1.0",
  "msg_id": "heart_uuid_123",
  "user_present": true,
  "face_present": true,
  "expression": "neutral",
  "pose": "sitting",
  "activity": "coding",
  "light": "indoor",
  "mic_state": "idle",
  "timestamp": 1781682312000,
  "personality": "tsundere",
  "face_confidence": 0.95,
  "pose_confidence": 0.88,
  "expression_confidence": 0.91,
  "camera_frame": "/9j/4AAQ..."
}
```

---

## 2. Conversation & Action Commands

### Client Speech Transcript (`SpeechPayload`)
Sent by the phone once a user statement has been transcribed.
- **Pydantic Schema**: `SpeechPayload`
- **Fields**:
  - `type` (string, constant `"speech"`)
  - `version` (string, constant `"1.0"`)
  - `msg_id` (string UUID)
  - `transcript` (string)
  - `user_present` (boolean)
  - `expression` (string)
  - `activity` (string)
  - `personality` (optional string, default `"tsundere"`)
  - `timestamp` (integer epoch ms)

```json
{
  "type": "speech",
  "version": "1.0",
  "msg_id": "speech_uuid_456",
  "transcript": "Explain this code to me.",
  "user_present": true,
  "expression": "neutral",
  "activity": "coding",
  "personality": "tsundere",
  "timestamp": 1781682330000
}
```

### Server Command Envelope (`CommandPayload`)
Sent by the server to instruct the phone UI on avatar expression, speech text, and background scheduler reminders.
- **Pydantic Schema**: `CommandPayload`
- **Fields**:
  - `type` (string, constant `"command"`)
  - `version` (string, constant `"1.0"`)
  - `response_id` (string)
  - `text` (string)
  - `emotion` (string: `"neutral"`, `"soft_happy"`, `"curious"`, `"sleeping"`, `"confused"`, `"gasp"`)
  - `intensity` (float `0.0` to `1.0`)
  - `voice_style` (string: `"gentle"`, `"soft_playful"`, `"whisper"`, `"neutral"`)
  - `pauses` (list of integers representing pause offsets in ms)
  - `sound_fx` (list of strings representing vocal sound effects like `"giggle"`)
  - `eye_anim` (string: `"normal_look"`, `"slow_blink"`, `"wide_blink"`, `"sleep"`, `"tilt"`, `"happy_squint"`, `"surprised_wide"`, `"angry_glare"`, `"sad_droop"`, `"wink"`, `"heart_eyes"`, `"star_eyes"`, `"dizzy"`)
  - `body_state` (string: `"idle_watch"`, `"dormant"`)

*Note: In `server.py`, the backend intercepts and extracts `"schedule_task"` from the LLM JSON block before routing the remaining command envelope downstream to the client.*

#### Kotlin Parsing (Android App)
The client parses this JSON block using Gson into `com.example.waifuphone.network.CommandResponse`. The phone client only reads the following subset of fields:
- `type` (String, default `"command"`)
- `emotion` (String, default `"neutral"`)
- `voice_style` (String, default `"gentle"`)
- `eye_anim` (String, default `"normal_look"`)
- `text` (String, default `""`)

```json
{
  "type": "command",
  "version": "1.0",
  "response_id": "speech_uuid_456",
  "text": "Fine, show me the code. But don't expect me to write it for you!",
  "emotion": "soft_happy",
  "intensity": 0.8,
  "voice_style": "gentle",
  "pauses": [400],
  "sound_fx": ["giggle"],
  "eye_anim": "happy_squint",
  "body_state": "idle_watch"
}
```

### Client Notification Update (`NotificationPayload`)
Forwarded by the phone when a system notification is intercepted from other apps.
- **Pydantic Schema**: `NotificationPayload`
- **Fields**:
  - `type` (string, constant `"notification"`)
  - `version` (string, constant `"1.0"`)
  - `msg_id` (string UUID)
  - `title` (string)
  - `text` (string)
  - `package_name` (optional string)
  - `timestamp` (integer epoch ms)

```json
{
  "type": "notification",
  "version": "1.0",
  "msg_id": "notif_uuid_789",
  "title": "GitHub",
  "text": "Pull Request #42 merged by Google",
  "package_name": "com.github.android",
  "timestamp": 1781682345000
}
```

### Client Interruption Trigger (`InterruptPayload`)
Sent by the phone when the user speaks while the Waifu is talking (barge-in).
- **Pydantic Schema**: `InterruptPayload`
- **Fields**:
  - `type` (string, constant `"interrupt"`)
  - `version` (string, constant `"1.0"`)
  - `msg_id` (string UUID)
  - `timestamp` (integer epoch ms)

```json
{
  "type": "interrupt",
  "version": "1.0",
  "msg_id": "int_uuid_332",
  "timestamp": 1781682350000
}
```

---

## 3. Audio Streaming Protocol

### Audio Start Frame (`AudioStartPayload`)
Indicates that a binary audio stream is starting.
- **Pydantic Schema**: `AudioStartPayload`
- **Fields**:
  - `type` (string, constant `"audio_start"`)
  - `version` (string, constant `"1.0"`)
  - `response_id` (string)
  - `stream_id` (integer)

```json
{
  "type": "audio_start",
  "version": "1.0",
  "response_id": "speech_uuid_456",
  "stream_id": 12
}
```

### Binary Audio Chunk Frame
Raw audio chunks are sent as binary WebSocket frames rather than JSON strings.
Each binary chunk is formatted with a **4-byte big-endian integer header** identifying the active `stream_id`, followed by the raw **16-bit Mono 16kHz PCM data**:

```
+-----------------------------------+----------------------------------------+
| Stream ID (4 Bytes, Big-Endian)   | Raw PCM Audio Bytes (16-bit, 16kHz)    |
| e.g. [0x00, 0x00, 0x00, 0x0C]     | [0xFF, 0x3A, 0x0E, 0x1B, ...]          |
| (maps to stream_id 12)            |                                        |
+-----------------------------------+----------------------------------------+
```
*Note: Any binary chunk whose Stream ID does not match the active `stream_id` on the client is discarded as stale.*

### Audio End Frame (`AudioEndPayload`)
Indicates that the active binary audio stream has concluded.
- **Pydantic Schema**: `AudioEndPayload`
- **Fields**:
  - `type` (string, constant `"audio_end"`)
  - `version` (string, constant `"1.0"`)
  - `response_id` (string)
  - `stream_id` (integer)

```json
{
  "type": "audio_end",
  "version": "1.0",
  "response_id": "speech_uuid_456",
  "stream_id": 12
}
```
*Note: When the client receives `audio_end`, it queues an empty ByteArray sentinel (`ByteArray(0)`) to the audio track player, indicating that the pipeline should drain and signal a finished state.*
