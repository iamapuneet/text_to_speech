"""Text loading, discovery, path mapping, and chunking utilities."""

from pathlib import Path
import re

from .config import MAX_CHUNK_LENGTH

TEXT_ENCODINGS = ("utf-8-sig", "utf-16", "cp1252", "latin-1")


def read_text_file(file_path: Path) -> str:
    """Read a text file cleanly across common Windows/Unix encodings."""
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")
    if not file_path.is_file():
        raise ValueError(f"Input path is not a file: {file_path}")

    last_error: Exception | None = None
    for encoding in TEXT_ENCODINGS:
        try:
            return file_path.read_text(encoding=encoding)
        except UnicodeDecodeError as exc:
            last_error = exc

    raise ValueError(f"Unable to decode text file {file_path}: {last_error}")


def count_words(text: str) -> int:
    """Return total whitespace-delimited words in text."""
    return len(text.split())


def discover_txt_files(input_dir: Path) -> list[Path]:
    """Return sorted visible .txt files under input_dir (recursively)."""
    if not input_dir.exists():
        return []

    files = [
        path
        for path in input_dir.rglob("*")
        if path.is_file()
        and path.suffix.lower() == ".txt"
        and not any(part.startswith((".", "~")) for part in path.relative_to(input_dir).parts)
    ]
    return sorted(files)


def build_output_path(
    input_file: Path,
    output_dir: Path,
    input_root: Path | None = None,
) -> Path:
    """Map an input .txt path to its corresponding .mp3 path in output_dir."""
    if input_root is not None:
        try:
            rel_path = input_file.resolve().relative_to(input_root.resolve())
            return (output_dir / rel_path).with_suffix(".mp3")
        except ValueError:
            pass
    return output_dir / f"{input_file.stem}.mp3"


def split_text(text: str, max_length: int = MAX_CHUNK_LENGTH) -> list[str]:
    """Split large text into Edge-TTS-safe chunks while respecting sentence boundaries."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []

    if len(cleaned) <= max_length:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?।])\s+", cleaned)
    chunks: list[str] = []
    current_chunk = ""

    for sentence in sentences:
        if len(sentence) > max_length:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            current_chunk = _append_long_sentence(sentence, max_length, chunks)
            continue

        candidate = f"{current_chunk} {sentence}".strip() if current_chunk else sentence
        if len(candidate) > max_length:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = sentence
        else:
            current_chunk = candidate

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks


def _append_long_sentence(sentence: str, max_length: int, chunks: list[str]) -> str:
    """Split an oversized sentence by words (or characters as fallback) into chunks."""
    temp = ""
    for word in sentence.split():
        if len(word) > max_length:
            if temp:
                chunks.append(temp.strip())
                temp = ""
            for start in range(0, len(word), max_length):
                piece = word[start : start + max_length]
                if len(piece) == max_length:
                    chunks.append(piece)
                else:
                    temp = piece
            continue

        candidate = f"{temp} {word}".strip() if temp else word
        if len(candidate) > max_length:
            chunks.append(temp.strip())
            temp = word
        else:
            temp = candidate

    return temp
