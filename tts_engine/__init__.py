"""Modular Hinglish/Hindi/English Edge TTS engine."""

from .config import (
    BASE_DIR,
    DEFAULT_INPUT_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_VOICE_KEY,
    MAX_CHUNK_LENGTH,
    VOICES,
    resolve_voice,
)
from .audio import merge_audio, text_to_speech
from .text_utils import (
    build_output_path,
    count_words,
    discover_txt_files,
    read_text_file,
    split_text,
)

__all__ = [
    "BASE_DIR",
    "DEFAULT_INPUT_DIR",
    "DEFAULT_OUTPUT_DIR",
    "DEFAULT_VOICE_KEY",
    "MAX_CHUNK_LENGTH",
    "VOICES",
    "resolve_voice",
    "merge_audio",
    "text_to_speech",
    "build_output_path",
    "count_words",
    "discover_txt_files",
    "read_text_file",
    "split_text",
]

