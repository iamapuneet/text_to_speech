"""Configuration constants and voice resolution."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = BASE_DIR / "input"
DEFAULT_OUTPUT_DIR = BASE_DIR / "output"

VOICES = {
    "1": {
        "name": "Hindi Male",
        "voice": "hi-IN-MadhurNeural",
    },
    "2": {
        "name": "Hindi Female",
        "voice": "hi-IN-SwaraNeural",
    },
    "3": {
        "name": "English India Male",
        "voice": "en-IN-PrabhatNeural",
    },
    "4": {
        "name": "English India Female",
        "voice": "en-IN-NeerjaNeural",
    },
}

DEFAULT_VOICE_KEY = "1"
MAX_CHUNK_LENGTH = 4500

DEFAULT_RATE = "+0%"
DEFAULT_PITCH = "+0Hz"
DEFAULT_VOLUME = "+0%"
DEFAULT_WATCH_INTERVAL = 2.0


def ensure_io_dirs(
    input_dir: Path = DEFAULT_INPUT_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> tuple[Path, Path]:
    """Ensure the input and output directories exist."""
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    return input_dir, output_dir


def resolve_voice(choice: str | None) -> tuple[str, str]:
    """Resolve a menu key ('1'-'4') or Edge TTS voice name to (display_name, voice_id)."""
    if not choice:
        default = VOICES[DEFAULT_VOICE_KEY]
        return default["name"], default["voice"]

    cleaned = choice.strip()
    if cleaned in VOICES:
        selected = VOICES[cleaned]
        return selected["name"], selected["voice"]

    for item in VOICES.values():
        if item["voice"].lower() == cleaned.lower():
            return item["name"], item["voice"]

    # Allow any custom Edge TTS voice identifier (e.g. en-US-AriaNeural)
    return cleaned, cleaned

