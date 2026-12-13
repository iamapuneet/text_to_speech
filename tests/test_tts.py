"""Unit tests for the Hinglish TTS package and CLI."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import hinglish_tts
from tts_engine.audio import merge_audio, text_to_speech
from tts_engine.config import resolve_voice
from tts_engine.runner import convert_folder, should_skip_conversion
from tts_engine.text_utils import (
    build_output_path,
    discover_txt_files,
    read_text_file,
    split_text,
)


class TestTextUtils(unittest.TestCase):
    def test_split_text_empty_and_short(self):
        self.assertEqual(split_text("   \n\t  "), [])
        self.assertEqual(split_text("Namaste dosto!"), ["Namaste dosto!"])

    def test_split_text_respects_hindi_and_english_sentences(self):
        text = "Pehla vakya hai। Doosra sentence! Teesra sentence?"
        chunks = split_text(text, max_length=25)
        self.assertEqual(
            chunks,
            ["Pehla vakya hai।", "Doosra sentence!", "Teesra sentence?"],
        )

    def test_split_text_handles_oversized_word(self):
        long_token = "a" * 25
        chunks = split_text(long_token, max_length=10)
        self.assertEqual(chunks, ["aaaaaaaaaa", "aaaaaaaaaa", "aaaaa"])

    def test_read_text_file_encodings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            utf8_file = root / "utf8.txt"
            utf8_file.write_text("Namaste 🙏", encoding="utf-8-sig")
            self.assertEqual(read_text_file(utf8_file), "Namaste 🙏")

            cp1252_file = root / "cp1252.txt"
            cp1252_file.write_bytes("Café — test".encode("cp1252"))
            self.assertEqual(read_text_file(cp1252_file), "Café — test")

    def test_discover_and_build_output_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            in_dir = root / "input"
            out_dir = root / "output"
            (in_dir / "sub").mkdir(parents=True)
            (in_dir / "a.txt").write_text("hello", encoding="utf-8")
            (in_dir / "sub" / "b.TXT").write_text("world", encoding="utf-8")
            (in_dir / ".hidden.txt").write_text("skip", encoding="utf-8")
            (in_dir / "notes.md").write_text("skip", encoding="utf-8")

            found = discover_txt_files(in_dir)
            self.assertEqual(found, [in_dir / "a.txt", in_dir / "sub" / "b.TXT"])
            self.assertEqual(
                build_output_path(in_dir / "sub" / "b.TXT", out_dir, input_root=in_dir),
                out_dir / "sub" / "b.mp3",
            )


class TestAudioAndRunner(unittest.TestCase):
    def test_resolve_voice(self):
        self.assertEqual(resolve_voice("1"), ("Hindi Male", "hi-IN-MadhurNeural"))
        self.assertEqual(resolve_voice("en-IN-NeerjaNeural"), ("English India Female", "en-IN-NeerjaNeural"))
        self.assertEqual(resolve_voice("en-US-AriaNeural"), ("en-US-AriaNeural", "en-US-AriaNeural"))

    def test_merge_audio_single_chunk_copies_without_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chunk = root / "chunk_0001.mp3"
            chunk.write_bytes(b"FAKE_MP3_DATA")
            dest = root / "output" / "final.mp3"

            with patch("tts_engine.audio.ensure_ffmpeg", return_value=None):
                ok = merge_audio([chunk], dest)

            self.assertTrue(ok)
            self.assertEqual(dest.read_bytes(), b"FAKE_MP3_DATA")

    def test_merge_audio_multiple_chunks_uses_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c1 = root / "c1.mp3"
            c2 = root / "c2.mp3"
            c1.write_bytes(b"1")
            c2.write_bytes(b"2")
            dest = root / "out.mp3"

            fake_proc = MagicMock(returncode=0, stderr="")
            with patch("tts_engine.audio.ensure_ffmpeg", return_value="ffmpeg"), patch(
                "tts_engine.audio.subprocess.run", return_value=fake_proc
            ) as mock_run:
                ok = merge_audio([c1, c2], dest)

            self.assertTrue(ok)
            mock_run.assert_called_once()
            # Ensure no stray concat_list.txt was left in current working directory
            self.assertFalse(Path("concat_list.txt").exists())

    def test_convert_folder_and_skip_logic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            in_dir = root / "input"
            out_dir = root / "output"
            in_dir.mkdir()
            (in_dir / "story.txt").write_text("Hello dosto!", encoding="utf-8")
            (in_dir / "blank.txt").write_text("   ", encoding="utf-8")

            async def fake_tts(text, voice, output_file=None, **_kwargs):
                output_file.parent.mkdir(parents=True, exist_ok=True)
                output_file.write_bytes(b"MP3")
                return output_file

            with patch("tts_engine.runner.text_to_speech", side_effect=fake_tts):
                stats1 = convert_folder(in_dir, out_dir, voice="hi-IN-MadhurNeural")
                self.assertEqual(stats1, {"created": 1, "skipped": 0, "empty": 1, "failed": 0})
                self.assertTrue((out_dir / "story.mp3").exists())

                # Second run should skip up-to-date MP3
                stats2 = convert_folder(in_dir, out_dir, voice="hi-IN-MadhurNeural")
                self.assertEqual(stats2, {"created": 0, "skipped": 1, "empty": 1, "failed": 0})

                # Touch txt file to make it newer than mp3 -> should regenerate
                mp3_mtime = (out_dir / "story.mp3").stat().st_mtime
                os.utime(in_dir / "story.txt", (mp3_mtime + 10, mp3_mtime + 10))
                self.assertFalse(should_skip_conversion(in_dir / "story.txt", out_dir / "story.mp3", False))
                stats3 = convert_folder(in_dir, out_dir, voice="hi-IN-MadhurNeural")
                self.assertEqual(stats3, {"created": 1, "skipped": 0, "empty": 1, "failed": 0})


class TestCLI(unittest.TestCase):
    def test_cli_list_voices_and_single_file(self):
        self.assertEqual(hinglish_tts.main(["--list-voices"]), 0)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            txt = root / "note.txt"
            mp3 = root / "note.mp3"
            txt.write_text("Test audio", encoding="utf-8")

            async def fake_tts(text, voice, output_file=None, **_kwargs):
                output_file.parent.mkdir(parents=True, exist_ok=True)
                output_file.write_bytes(b"MP3")
                return output_file

            with patch("tts_engine.runner.text_to_speech", side_effect=fake_tts):
                rc = hinglish_tts.main([str(txt), "-o", str(mp3), "-v", "2"])

            self.assertEqual(rc, 0)
            self.assertTrue(mp3.exists())

    def test_cli_missing_input_returns_error(self):
        rc = hinglish_tts.main(["does_not_exist_12345.txt"])
        self.assertEqual(rc, 1)

    def test_cli_auto_batch_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            in_dir = root / "input"
            out_dir = root / "output"
            in_dir.mkdir()
            (in_dir / "one.txt").write_text("Pehla file", encoding="utf-8")
            (in_dir / "two.txt").write_text("Doosra file", encoding="utf-8")

            async def fake_tts(text, voice, output_file=None, **_kwargs):
                output_file.parent.mkdir(parents=True, exist_ok=True)
                output_file.write_bytes(b"MP3")
                return output_file

            with patch("tts_engine.runner.text_to_speech", side_effect=fake_tts):
                rc = hinglish_tts.main(["--auto", "-i", str(in_dir), "-o", str(out_dir)])

            self.assertEqual(rc, 0)
            self.assertTrue((out_dir / "one.mp3").exists())
            self.assertTrue((out_dir / "two.mp3").exists())


if __name__ == "__main__":
    unittest.main()
