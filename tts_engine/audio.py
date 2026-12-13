"""Speech synthesis (Edge TTS) and MP3 merging (FFmpeg)."""

import asyncio
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid

from .config import (
    DEFAULT_OUTPUT_DIR,
    DEFAULT_PITCH,
    DEFAULT_RATE,
    DEFAULT_VOLUME,
)
from .text_utils import split_text

try:
    import edge_tts
except ImportError:  # pragma: no cover - handled cleanly at runtime
    edge_tts = None


def ensure_ffmpeg() -> str | None:
    """Return path to ffmpeg executable via PATH or optional imageio-ffmpeg fallback."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _escape_concat_path(path: Path) -> str:
    """Escape a file path for FFmpeg's concat demuxer list file."""
    return str(path.resolve()).replace("'", "'\\''")


def merge_audio(audio_files: list[str | Path], output_file: str | Path) -> bool:
    """Merge MP3 chunk files into a single final MP3 file."""
    if not audio_files:
        return False

    paths = [Path(p) for p in audio_files]
    dest = Path(output_file)
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Edge TTS already produces a valid MP3; skip ffmpeg re-encoding for single-chunk inputs.
    if len(paths) == 1:
        shutil.copy2(paths[0], dest)
        return True

    ffmpeg_exe = ensure_ffmpeg()
    if ffmpeg_exe is None:
        print("\n❌ FFmpeg nahi mila! Multiple audio chunks merge karne ke liye FFmpeg install karo.")
        return False

    with tempfile.TemporaryDirectory(prefix="tts_concat_") as concat_dir:
        concat_file = Path(concat_dir) / "concat_list.txt"
        lines = [f"file '{_escape_concat_path(audio)}'\n" for audio in paths]
        concat_file.write_text("".join(lines), encoding="utf-8")

        command = [
            ffmpeg_exe,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(dest),
        ]

        result = subprocess.run(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )

    if result.returncode != 0:
        print("\n❌ Audio merge failed!")
        print(result.stderr)
        return False

    return True


async def _synthesize_chunk(
    chunk: str,
    chunk_file: Path,
    voice: str,
    rate: str,
    pitch: str,
    volume: str,
    retries: int = 3,
) -> None:
    """Synthesize a single text chunk to MP3 with transient-error retries."""
    if edge_tts is None:
        raise RuntimeError(
            "edge-tts package is not installed. Run: pip install -r requirements.txt"
        )

    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            communicate = edge_tts.Communicate(
                text=chunk,
                voice=voice,
                rate=rate,
                pitch=pitch,
                volume=volume,
            )
            await communicate.save(str(chunk_file))
            return
        except Exception as exc:
            last_error = exc
            if attempt < retries:
                await asyncio.sleep(1.5 * attempt)

    raise RuntimeError(f"Chunk synthesis failed after {retries} attempts: {last_error}") from last_error


async def text_to_speech(
    text: str,
    voice: str,
    output_file: Path | None = None,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
) -> Path | None:
    """Convert text to an MP3 file and return its path, or None on failure."""
    chunks = split_text(text)
    if not chunks:
        print("❌ Text empty hai!")
        return None

    if len(chunks) > 1 and ensure_ffmpeg() is None:
        print(
            "\n❌ FFmpeg system PATH me nahi mila! "
            f"{len(chunks)} chunks merge karne ke liye FFmpeg zaroori hai."
        )
        return None

    if output_file is None:
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        final_file = output_dir / f"Hinglish_TTS_{timestamp}_{unique_id}.mp3"
    else:
        final_file = Path(output_file)
        final_file.parent.mkdir(parents=True, exist_ok=True)

    print("\n📖 Text prepare ho raha hai...")
    print(f"🧩 Total chunks: {len(chunks)}")
    print("🎙️ Speech generation start...\n")

    with tempfile.TemporaryDirectory(prefix="temp_tts_") as temp_dir_str:
        temp_dir = Path(temp_dir_str)
        audio_files: list[Path] = []

        for i, chunk in enumerate(chunks, start=1):
            chunk_file = temp_dir / f"chunk_{i:04d}.mp3"
            print(f"🔊 Chunk {i}/{len(chunks)} generate ho raha hai...")
            await _synthesize_chunk(chunk, chunk_file, voice, rate, pitch, volume)
            audio_files.append(chunk_file)

        if len(audio_files) > 1:
            print("\n🔗 Sab audio parts merge ho rahe hain...")

        if merge_audio(audio_files, final_file):
            print("\n" + "=" * 50)
            print("✅ SUCCESS!")
            print("=" * 50)
            print("📁 Audio saved at:")
            print(final_file.resolve())
            print("=" * 50)
            return final_file

    print("❌ Final audio create nahi ho saka.")
    return None

