"""CLI entrypoint for Hinglish / Hindi / English Edge TTS."""

import argparse
from pathlib import Path
import sys

from tts_engine import (
    DEFAULT_INPUT_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_VOICE_KEY,
    VOICES,
    build_output_path,
    merge_audio,
    resolve_voice,
    split_text,
    text_to_speech,
)
from tts_engine.config import (
    DEFAULT_PITCH,
    DEFAULT_RATE,
    DEFAULT_VOLUME,
    DEFAULT_WATCH_INTERVAL,
    ensure_io_dirs,
)
from tts_engine.runner import (
    convert_file,
    convert_folder,
    print_voices,
    run_interactive,
    watch_folder,
)

__all__ = [
    "VOICES",
    "split_text",
    "merge_audio",
    "text_to_speech",
    "main",
]


def _configure_console_encoding() -> None:
    """Ensure UTF-8 console output on Windows terminals."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Convert .txt files or pasted text into MP3 audio using Edge TTS.",
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="Optional .txt file or folder path to convert automatically.",
    )
    parser.add_argument(
        "-a",
        "--auto",
        action="store_true",
        help="Automatically convert all .txt files from input/ to output/.",
    )
    parser.add_argument(
        "-w",
        "--watch",
        action="store_true",
        help="Watch input/ folder and automatically create MP3 when .txt is added.",
    )
    parser.add_argument(
        "-i",
        "--input",
        dest="input_path",
        help=f"Input .txt file or folder (default: {DEFAULT_INPUT_DIR}).",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output_path",
        help=f"Output .mp3 file or folder (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "-v",
        "--voice",
        default=DEFAULT_VOICE_KEY,
        help="Voice number (1-4) or Edge TTS voice name (default: 1).",
    )
    parser.add_argument("--rate", default=DEFAULT_RATE, help="Speech rate (default: +0%%).")
    parser.add_argument("--pitch", default=DEFAULT_PITCH, help="Speech pitch (default: +0Hz).")
    parser.add_argument("--volume", default=DEFAULT_VOLUME, help="Speech volume (default: +0%%).")
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_WATCH_INTERVAL,
        help="Polling interval in seconds for --watch mode (default: 2.0).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Regenerate MP3 even if an up-to-date MP3 already exists.",
    )
    parser.add_argument(
        "--list-voices",
        action="store_true",
        help="Show available built-in voices and exit.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run CLI in automatic, watch, single-file, or interactive mode."""
    _configure_console_encoding()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_voices:
        print_voices()
        return 0

    input_target = Path(args.source or args.input_path) if (args.source or args.input_path) else DEFAULT_INPUT_DIR
    output_target = Path(args.output_path) if args.output_path else DEFAULT_OUTPUT_DIR

    # Always prepare the default input/output workspace folders.
    ensure_io_dirs(DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR)

    voice_name, voice_id = resolve_voice(args.voice)
    tts_kwargs = {
        "rate": args.rate,
        "pitch": args.pitch,
        "volume": args.volume,
    }

    try:
        if args.watch:
            if input_target.is_file():
                print("❌ --watch mode requires a folder path, not a single file.")
                return 1
            print(f"\n🎤 Selected: {voice_name} ({voice_id})")
            watch_folder(
                input_dir=input_target,
                output_dir=output_target,
                voice=voice_id,
                interval=args.interval,
                overwrite=args.overwrite,
                **tts_kwargs,
            )
            return 0

        if args.source or args.input_path or args.auto:
            print(f"\n🎤 Selected: {voice_name} ({voice_id})")
            if input_target.is_file():
                mp3_path = (
                    output_target
                    if output_target.suffix.lower() == ".mp3"
                    else build_output_path(input_target, output_target, input_root=DEFAULT_INPUT_DIR)
                )
                status, _ = convert_file(
                    txt_path=input_target,
                    output_path=mp3_path,
                    voice=voice_id,
                    overwrite=args.overwrite or bool(args.source or args.input_path),
                    **tts_kwargs,
                )
                return 1 if status == "failed" else 0

            if args.source or args.input_path:
                if not input_target.exists():
                    print(f"❌ Input path nahi mila: {input_target}")
                    return 1

            stats = convert_folder(
                input_dir=input_target,
                output_dir=output_target,
                voice=voice_id,
                overwrite=args.overwrite,
                **tts_kwargs,
            )
            return 1 if stats["failed"] else 0

        return run_interactive(
            input_dir=DEFAULT_INPUT_DIR,
            output_dir=DEFAULT_OUTPUT_DIR,
            **tts_kwargs,
        )

    except KeyboardInterrupt:
        print("\n\n⚠️ Process cancelled.")
        return 130
    except Exception as exc:
        print(f"\n❌ Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
