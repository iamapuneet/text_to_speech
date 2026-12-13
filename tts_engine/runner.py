"""Runners for single-file, batch input folder, watch mode, and interactive CLI."""

import asyncio
from pathlib import Path
import time

from .audio import text_to_speech
from .config import (
    DEFAULT_PITCH,
    DEFAULT_RATE,
    DEFAULT_VOICE_KEY,
    DEFAULT_VOLUME,
    DEFAULT_WATCH_INTERVAL,
    VOICES,
    ensure_io_dirs,
    resolve_voice,
)
from .text_utils import (
    build_output_path,
    count_words,
    discover_txt_files,
    read_text_file,
)


def print_voices() -> None:
    """Display available built-in voices."""
    print("\nAvailable Voices:\n")
    for key, data in VOICES.items():
        print(f"{key}. {data['name']} ({data['voice']})")


def prompt_voice(default_key: str = DEFAULT_VOICE_KEY) -> tuple[str, str]:
    """Prompt user to pick a voice and return (display_name, voice_id)."""
    print_voices()
    choice = input(f"\nVoice choose karo [Default: {default_key}]: ").strip()
    if not choice:
        choice = default_key
    name, voice = resolve_voice(choice)
    print(f"\n🎤 Selected: {name} ({voice})")
    return name, voice


def should_skip_conversion(txt_path: Path, mp3_path: Path, overwrite: bool) -> bool:
    """Skip conversion when an up-to-date non-empty MP3 already exists."""
    if overwrite or not mp3_path.exists():
        return False
    mp3_stat = mp3_path.stat()
    if mp3_stat.st_size == 0:
        return False
    return mp3_stat.st_mtime >= txt_path.stat().st_mtime


def convert_file(
    txt_path: Path,
    output_path: Path,
    voice: str,
    overwrite: bool = False,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
) -> tuple[str, Path | None]:
    """Convert one .txt file into an .mp3 file and return (status, output_path)."""
    if should_skip_conversion(txt_path, output_path, overwrite):
        print(f"⏭️  Skipped (already up to date): {txt_path.name} -> {output_path.name}")
        return "skipped", output_path

    try:
        text = read_text_file(txt_path).strip()
    except Exception as exc:
        print(f"❌ Failed to read {txt_path}: {exc}")
        return "failed", None

    if not text:
        print(f"⚠️  Skipped empty file: {txt_path.name}")
        return "empty", None

    print(f"\n📄 Input file : {txt_path}")
    print(f"🎵 Output file: {output_path}")
    print(f"📊 Total words: {count_words(text):,}")

    result = asyncio.run(
        text_to_speech(
            text=text,
            voice=voice,
            output_file=output_path,
            rate=rate,
            pitch=pitch,
            volume=volume,
        )
    )
    if result is None:
        return "failed", None
    return "created", result


def convert_folder(
    input_dir: Path,
    output_dir: Path,
    voice: str,
    overwrite: bool = False,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
) -> dict[str, int]:
    """Automatically convert all .txt files in input_dir to .mp3 files in output_dir."""
    ensure_io_dirs(input_dir, output_dir)
    txt_files = discover_txt_files(input_dir)

    stats = {"created": 0, "skipped": 0, "empty": 0, "failed": 0}
    if not txt_files:
        print(f"\n📂 '{input_dir}' me koi .txt file nahi mili.")
        print(f"💡 Apni .txt file '{input_dir}' folder me daalo aur dubara run karo.")
        return stats

    print(f"\n📂 Found {len(txt_files)} .txt file(s) in '{input_dir}':")
    for txt_path in txt_files:
        mp3_path = build_output_path(txt_path, output_dir, input_root=input_dir)
        status, _ = convert_file(
            txt_path=txt_path,
            output_path=mp3_path,
            voice=voice,
            overwrite=overwrite,
            rate=rate,
            pitch=pitch,
            volume=volume,
        )
        stats[status] += 1

    print("\n" + "-" * 50)
    print(
        f"📊 Summary: {stats['created']} created, "
        f"{stats['skipped']} skipped, "
        f"{stats['empty']} empty, "
        f"{stats['failed']} failed"
    )
    print("-" * 50)
    return stats


def watch_folder(
    input_dir: Path,
    output_dir: Path,
    voice: str,
    interval: float = DEFAULT_WATCH_INTERVAL,
    overwrite: bool = False,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
) -> None:
    """Continuously watch input_dir and auto-convert new or updated .txt files."""
    ensure_io_dirs(input_dir, output_dir)
    print("\n" + "=" * 50)
    print("👀 AUTO-WATCH MODE ACTIVE")
    print("=" * 50)
    print(f"📥 Drop .txt files in : {input_dir.resolve()}")
    print(f"📤 MP3s auto-saved in : {output_dir.resolve()}")
    print("⏹️  Stop karne ke liye Ctrl+C press karo.\n")

    seen_mtimes: dict[Path, float] = {}
    first_pass = True

    try:
        while True:
            for txt_path in discover_txt_files(input_dir):
                mtime = txt_path.stat().st_mtime
                if seen_mtimes.get(txt_path) == mtime:
                    continue

                mp3_path = build_output_path(txt_path, output_dir, input_root=input_dir)
                force_overwrite = overwrite and first_pass
                if force_overwrite or not should_skip_conversion(txt_path, mp3_path, overwrite=False):
                    convert_file(
                        txt_path=txt_path,
                        output_path=mp3_path,
                        voice=voice,
                        overwrite=True,
                        rate=rate,
                        pitch=pitch,
                        volume=volume,
                    )
                seen_mtimes[txt_path] = mtime

            first_pass = False
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n\n🛑 Watch mode stopped.")


def _read_pasted_text() -> str:
    """Read multi-line pasted text from stdin until DONE or EOF."""
    print("\n" + "-" * 50)
    print("📝 Apna text paste karo.")
    print("⌨️  Complete hone ke baad:")
    print("Type karo: DONE")
    print("-" * 50 + "\n")

    lines: list[str] = []
    while True:
        try:
            line = input()
            if line.strip() == "DONE":
                break
            lines.append(line)
        except EOFError:
            break
    return "\n".join(lines).strip()


def _clean_user_path(raw: str) -> Path:
    """Strip surrounding quotes/whitespace from terminal-pasted or dragged paths."""
    cleaned = raw.strip().strip('"').strip("'")
    return Path(cleaned).expanduser()


def run_interactive(
    input_dir: Path,
    output_dir: Path,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
) -> int:
    """Run interactive CLI menu with automatic folder, file, watch, and paste modes."""
    ensure_io_dirs(input_dir, output_dir)
    pending_files = discover_txt_files(input_dir)

    print("\n" + "=" * 50)
    print("🎙️ HINGLISH / HINDI EDGE TTS")
    print("=" * 50)
    print(f"📥 Input folder : {input_dir}")
    print(f"📤 Output folder: {output_dir}")

    _, voice = prompt_voice()

    print("\nChoose Mode:")
    print(f"1. Auto-convert all .txt files from input/ ({len(pending_files)} file(s) found)")
    print("2. Convert a specific .txt file path")
    print("3. Watch input/ folder (auto-create MP3 whenever .txt is added)")
    print("4. Paste text manually")

    default_mode = "1" if pending_files else "2"
    mode = input(f"\nMode choose karo [Default: {default_mode}]: ").strip() or default_mode

    if mode == "1":
        stats = convert_folder(
            input_dir=input_dir,
            output_dir=output_dir,
            voice=voice,
            rate=rate,
            pitch=pitch,
            volume=volume,
        )
        return 1 if stats["failed"] else 0

    if mode == "2":
        raw_path = input("\n📄 .txt file ka path enter/drag karo: ")
        if not raw_path.strip():
            print("❌ Koi file path nahi diya gaya!")
            return 1
        txt_path = _clean_user_path(raw_path)
        if txt_path.is_dir():
            stats = convert_folder(
                input_dir=txt_path,
                output_dir=output_dir,
                voice=voice,
                rate=rate,
                pitch=pitch,
                volume=volume,
            )
            return 1 if stats["failed"] else 0
        if not txt_path.exists():
            print(f"❌ File nahi mili: {txt_path}")
            return 1
        mp3_path = build_output_path(txt_path, output_dir, input_root=input_dir)
        status, _ = convert_file(
            txt_path=txt_path,
            output_path=mp3_path,
            voice=voice,
            overwrite=True,
            rate=rate,
            pitch=pitch,
            volume=volume,
        )
        return 1 if status == "failed" else 0

    if mode == "3":
        watch_folder(
            input_dir=input_dir,
            output_dir=output_dir,
            voice=voice,
            rate=rate,
            pitch=pitch,
            volume=volume,
        )
        return 0

    if mode == "4":
        text = _read_pasted_text()
        if not text:
            print("\n❌ Text empty hai!")
            return 1
        print(f"\n📊 Total words: {count_words(text):,}")
        result = asyncio.run(
            text_to_speech(
                text=text,
                voice=voice,
                output_dir=output_dir,
                rate=rate,
                pitch=pitch,
                volume=volume,
            )
        )
        return 0 if result is not None else 1

    print(f"\n❌ Invalid mode: {mode}")
    return 1
