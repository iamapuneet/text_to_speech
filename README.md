

# 🎙️ Text to Speech

A powerful cross-platform **Python Text-to-Speech application** built using **Microsoft Edge TTS**.

It converts Hindi, Hinglish, and English text into high-quality MP3 audio and supports extremely large text inputs.

## ✨ Features

- 🎙️ High-quality Microsoft Edge Neural voices
- 🇮🇳 Hindi Male and Female voices
- 🇮🇳 Indian English voices
- 📝 Supports Hindi, Hinglish, and English text
- 📚 Supports very large text, including 10,000, 20,000+ words
- 📂 Dedicated `input/` and `output/` folders for `.txt` -> `.mp3` conversion
- ⚡ **Automatic batch mode**: drop `.txt` files into `input/` and generate matching `.mp3` files in `output/`
- 👀 **Auto-watch mode** (`--watch`): automatically converts new or updated `.txt` files as soon as they are added
- 📄 Single `.txt` file CLI & interactive paste support
- 🧩 Automatically splits large text into safe chunks
- 🔗 Automatically merges multi-chunk audio into one MP3 file (and skips FFmpeg for single-chunk inputs)
- 🗑️ Automatically removes temporary files
- 📱 Works on Android with Termux
- 🐧 Works on Linux
- 🪟 Works on Windows
- 🍎 Works on macOS

---

## 📦 Installation

### 📱 Android (Termux)

```bash
pkg update && pkg upgrade -y
pkg install python ffmpeg git -y
```

Clone the repository:

```bash
git clone https://github.com/heyitssuzain/text_to_speech.git
```

Open the project folder:

```bash
cd text_to_speech
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Run the program:

```bash
python hinglish_tts.py
```

---

### 🐧 Ubuntu / Debian

```bash
sudo apt update
sudo apt install python3 python3-pip ffmpeg git -y
```

Clone the repository:

```bash
git clone https://github.com/heyitssuzain/text_to_speech.git
cd text_to_speech
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run:

```bash
python3 hinglish_tts.py
```

---

### 🐧 Fedora

```bash
sudo dnf install python3 ffmpeg git
```

Then:

```bash
git clone https://github.com/heyitssuzain/text_to_speech.git
cd text_to_speech
pip install -r requirements.txt
python3 hinglish_tts.py
```

---

### 🐧 Arch Linux

```bash
sudo pacman -S python ffmpeg git
```

Then:

```bash
git clone https://github.com/heyitssuzain/text_to_speech.git
cd text_to_speech
pip install -r requirements.txt
python hinglish_tts.py
```

---

### 🍎 macOS

Install Python, Git, and FFmpeg:

```bash
brew install python ffmpeg git
```

Then:

```bash
git clone https://github.com/heyitssuzain/text_to_speech.git
cd text_to_speech
pip install -r requirements.txt
python3 hinglish_tts.py
```

---

### 🪟 Windows

Clone the repository:

```powershell
git clone https://github.com/heyitssuzain/text_to_speech.git
cd text_to_speech
```

Install Python dependencies:

```powershell
pip install -r requirements.txt
```

Install FFmpeg and make sure it is available in your system PATH.

Run:

```powershell
python hinglish_tts.py
```

---

## 🎤 Available Voices

| Option | Voice | Language |
|---|---|---|
| `1` | Hindi Male | `hi-IN-MadhurNeural` |
| `2` | Hindi Female | `hi-IN-SwaraNeural` |
| `3` | Indian English Male | `en-IN-PrabhatNeural` |
| `4` | Indian English Female | `en-IN-NeerjaNeural` |

---

## 🚀 How to Use

### 1. Automatic Folder Conversion (`input/` -> `output/`)

Put one or more `.txt` files inside the `input/` folder (for example `input/story.txt`), then run:

```bash
python hinglish_tts.py --auto
```

Each `.txt` file is automatically converted into a matching `.mp3` file in `output/` (for example `output/story.mp3`). Existing up-to-date `.mp3` files are skipped unless `--overwrite` is passed.

### 2. Auto-Watch Mode (Create MP3 Automatically on New `.txt`)

Keep the watcher running so any `.txt` file you add or update in `input/` is converted to `.mp3` in `output/` automatically:

```bash
python hinglish_tts.py --watch
```

### 3. Convert a Specific `.txt` File

```bash
python hinglish_tts.py path/to/notes.txt
python hinglish_tts.py input/story.txt --voice 2
python hinglish_tts.py input/story.txt -o output/custom_name.mp3
```

### 4. Interactive Mode

Run without arguments to choose between `input/` auto-conversion, a `.txt` file path, watch mode, or pasting text manually (`DONE` to finish):

```bash
python hinglish_tts.py
```

---

## 📁 Input & Output

- Put `.txt` files in: `input/`
- Generated `.mp3` files are saved in: `output/`
- Manual pasted-text runs get unique names like:

```text
output/Hinglish_TTS_20260831_123456_a1b2c3d4.mp3
```

---

## 📱 Android Storage Permission

For Termux storage access, run:

```bash
termux-setup-storage
```

Then allow the storage permission.

---

## 📂 Project Structure

```text
text_to_speech/
│
├── hinglish_tts.py          # CLI entrypoint
├── tts_engine/              # Modular TTS package
│   ├── __init__.py
│   ├── config.py            # Voices, defaults, folder paths
│   ├── text_utils.py        # Multi-encoding reader, discovery, chunking
│   ├── audio.py             # Edge TTS synthesis & FFmpeg merging
│   └── runner.py            # Auto batch, watch mode, interactive CLI
├── input/                   # Drop .txt files here
├── output/                  # Auto-generated .mp3 files land here
├── tests/                   # Unit tests
│   └── test_tts.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🛠️ Technologies Used

- Python
- Microsoft Edge TTS
- FFmpeg
- AsyncIO

---

## ⚠️ Important

An active internet connection is required because Microsoft Edge TTS generates speech using an online service.

FFmpeg is required to merge large text audio chunks into one final MP3 file.

---

## 🤝 Contributing

Contributions, suggestions, and improvements are welcome!

1. Fork this repository
2. Create a new branch
3. Make your changes
4. Submit a Pull Request

---

## 📜 License

This project is licensed under the MIT License.

---

## ⭐ Support

If you like this project, consider giving it a ⭐ on GitHub!

### 🔗 Repository

https://github.com/heyitssuzain/text_to_speech

---

Made with ❤️ by [heyitssuzain](https://github.com/heyitssuzain)
