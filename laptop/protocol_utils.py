# Import the logging module to log warnings or info
import logging

# Get the logger instance for the server
logger = logging.getLogger("WaifuServer")

# Global set of allowed emotion strings to prevent invalid UI states
ALLOWED_EMOTIONS = {"neutral", "soft_happy", "curious", "sleeping", "confused", "gasp"}
# Global set of allowed eye animation names matching the rendering pipeline
ALLOWED_EYE_ANIMS = {
    "normal_look", "slow_blink", "wide_blink", "sleep", "tilt",
    "happy_squint", "surprised_wide", "angry_glare", "sad_droop",
    "wink", "heart_eyes", "star_eyes", "dizzy"
}

# Normalizes and sanitizes values received from the LLM to fit constraints
def normalize_command(command: dict, response_id: str) -> dict:
    """
    Normalizes the dict response from the LLM to strictly match CommandPayload structure
    and maps values to valid states.
    """
    # 1. Enforce types and structural presence with safe defaults if keys are missing
    normalized = {
        "type": "command",
        "version": "1.0",
        "response_id": response_id,
        "text": str(command.get("text", "")).strip(),
        "emotion": str(command.get("emotion", "neutral")).strip().lower(),
        "intensity": float(command.get("intensity", 0.5) if command.get("intensity") is not None else 0.5),
        "voice_style": str(command.get("voice_style", "gentle")).strip().lower(),
        "pauses": command.get("pauses") if isinstance(command.get("pauses"), list) else [],
        "sound_fx": command.get("sound_fx") if isinstance(command.get("sound_fx"), list) else [],
        "eye_anim": str(command.get("eye_anim", "normal_look")).strip(),
        "body_state": str(command.get("body_state", "idle_watch")).strip().lower()
    }

    # 2. Map LLM variations of emotions to the allowed set using string matches
    if normalized["emotion"] not in ALLOWED_EMOTIONS:
        # Default fallback emotion is neutral
        mapped = "neutral"
        # Check if any allowed emotion is a substring of the LLM-provided emotion
        for emo in ALLOWED_EMOTIONS:
            if emo in normalized["emotion"] or normalized["emotion"] in emo:
                mapped = emo
                break
        # Map specific synonyms
        if normalized["emotion"] == "happy":
            mapped = "soft_happy"
        elif normalized["emotion"] == "sleep":
            mapped = "sleeping"
        # Log a warning that we did a normalization override
        logger.warning(f"Mapping invalid emotion '{normalized['emotion']}' to '{mapped}'")
        normalized["emotion"] = mapped

    # 3. Map LLM variations of eye animations to the allowed set
    # Replace spaces with underscores and convert to lowercase
    eye_anim_lower = normalized["eye_anim"].lower().replace(" ", "_")
    if eye_anim_lower not in ALLOWED_EYE_ANIMS:
        # Default fallback eye animation
        mapped_anim = "normal_look"
        # Search for substring matches
        for anim in ALLOWED_EYE_ANIMS:
            if anim in eye_anim_lower or eye_anim_lower in anim:
                mapped_anim = anim
                break
        # Log warning about the override mapping
        logger.warning(f"Mapping invalid eye_anim '{normalized['eye_anim']}' to '{mapped_anim}'")
        normalized["eye_anim"] = mapped_anim
    else:
        # Store the normalized lowercase string if it's already allowed
        normalized["eye_anim"] = eye_anim_lower

    # 4. Limit intensity value strictly to the [0.0, 1.0] float range
    normalized["intensity"] = max(0.0, min(1.0, normalized["intensity"]))

    # Return the clean normalized dictionary
    return normalized
