# AutoSub

**Automatic subtitle generator powered by Faster-Whisper AI**, with NLP keyword detection, retention-optimized styling, and export support for DaVinci Resolve, CapCut, and Premiere Pro.

Built for content creators working with TikTok, YouTube Shorts, and Instagram Reels.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## Features

| Feature | CLI | Pro |
|---|---|---|
| Whisper AI transcription | ✅ | ✅ |
| 99+ language support | ✅ | ✅ |
| Word-level timestamps | ✅ | ✅ |
| Batch processing | ✅ | ✅ |
| NLP keyword detection | ❌ | ✅ |
| Retention-style presets | ❌ | ✅ |
| Styling metadata (colors, animations) | ❌ | ✅ |
| GUI (Tkinter) | ❌ | ✅ |
| Retention score | ❌ | ✅ |
| Quality assurance checks | ❌ | ✅ |
| Export: DaVinci Resolve (EDL + Fusion) | ❌ | ✅ |
| Export: CapCut JSON | ❌ | ✅ |
| Export: Premiere Pro TSV | ❌ | ✅ |
| Export: ASS/SSA subtitles | ❌ | ✅ |

---

## How It Works

AutoSub processes video files through a pipeline: it extracts the audio track via FFmpeg, runs transcription through Faster-Whisper with word-level timestamps, and optionally passes the result through an NLP processor to detect emphasis keywords. The style generator then assigns colors, sizes, and animation metadata to each word segment. Finally, the exporter writes the output in the selected formats.

---

## Tech Stack

- **[Faster-Whisper](https://github.com/guillaumekln/faster-whisper)** — CTranslate2-optimized Whisper for fast CPU/GPU transcription
- **[spaCy](https://spacy.io/) / [NLTK](https://www.nltk.org/)** — NLP for keyword detection (spaCy preferred, NLTK as fallback, rule-based as last resort)
- **[FFmpeg](https://ffmpeg.org/)** — Audio extraction (16kHz mono WAV, optimal for Whisper)
- **[Tkinter](https://docs.python.org/3/library/tkinter.html)** — Cross-platform GUI for the Pro version
- **[PyYAML](https://pyyaml.org/)** — Configuration management via `config.yaml`

---

## Installation

### 1. Install FFmpeg

**Windows:**
```bash
winget install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg
```

### 2. Clone the Repository

```bash
git clone https://github.com/your-username/autosub.git
cd autosub
```

### 3. Create Virtual Environment and Install Dependencies

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 4. (Optional) Install spaCy Model for Better NLP

```bash
python -m spacy download pt_core_news_sm
```

> On Windows you can also run `install.bat` to do all of the above automatically.

---

## Usage

### Pro — Graphical Interface

```
AutoSub_Pro.bat            # Windows
python autosub_pro_gui.py  # macOS / Linux
```

### Pro — Command Line

```bash
# TikTok preset (1-2 words, bounce animation)
python autosub_pro.py video.mp4 --preset tiktok_viral

# YouTube Shorts preset
python autosub_pro.py video.mp4 --preset youtube_shorts

# English language, small model
python autosub_pro.py video.mp4 -l en -m small --max-words 3

# Disable NLP for faster processing
python autosub_pro.py video.mp4 --no-nlp
```

### CLI — Lightweight / Scripting

`subtitle_generator.py` is the core transcription engine and also works as a standalone CLI for quick jobs or scripting:

```bash
# Simple subtitle generation
python subtitle_generator.py video.mp4

# Specify language
python subtitle_generator.py video.mp4 -l en

# Use a larger model for better accuracy
python subtitle_generator.py video.mp4 --model small

# Word-level timestamps
python subtitle_generator.py video.mp4 --word-level

# Uppercase captions + custom output folder
python subtitle_generator.py video.mp4 --format upper -o ./subtitles/

# Batch processing
python subtitle_generator.py *.mp4 --output ./subtitles/
```

---

## Output Files

| File | Description |
|---|---|
| `video.srt` | Standard subtitle file |
| `video_styled.srt` | SRT with styling metadata (colors, animations, sizes) |
| `video_keywords.txt` | List of detected emphasis keywords |
| `video_report.json` | Processing statistics and retention score |
| `video_davinci.edl` | DaVinci Resolve markers |
| `video_fusion.comp` | DaVinci Fusion Text+ composition |
| `video_capcut.json` | CapCut import file |
| `video_premiere.tsv` | Premiere Pro markers |
| `video.ass` | ASS/SSA subtitle format |

---

## Styled SRT Format

The Pro version adds metadata tags to SRT entries so video editors can read emphasis data programmatically:

```srt
1
00:00:00,000 --> 00:00:00,600
[COLOR:#FFFF00][SIZE:large][ANIM:bounce]
INCRÍVEL

2
00:00:00,600 --> 00:00:01,200
[COLOR:#FFFFFF][SIZE:normal][ANIM:pop]
isso é
```

### Color Scheme

| Type | Color | Example words |
|---|---|---|
| Normal | White `#FFFFFF` | common words |
| Emphasis | Yellow `#FFFF00` | muito, incrível |
| Strong | Orange `#FF6600` | agora, pare |
| Emotion | Red `#FF0000` | amor, ódio |
| Number | Cyan `#00FFFF` | 3x, 100% |
| Name | Magenta `#FF00FF` | proper nouns |

---

## Style Presets

| Preset | Words/segment | Animation | Duration |
|---|---|---|---|
| `tiktok_viral` | 1–2 | bounce | 0.4–0.8s |
| `youtube_shorts` | 2–3 | fade | 0.5–1.0s |
| `instagram_reels` | 2 | slide | 0.4–0.7s |
| `minimal` | 5 | none | 0.5–2.0s |

Custom presets can be defined in `config.yaml`.

---

## Editor Integration

### DaVinci Resolve
1. **File → Import → Subtitle** — select `.srt`
2. Or **File → Import → Timeline** — select `.edl` for markers
3. For Fusion compositions, run the generated `_fusion.py` script inside DaVinci's Script Editor

### CapCut
1. **Text → Import** — select `_capcut.json`

### Premiere Pro
1. **File → Import** — select `.srt` for subtitles
2. Or **Markers panel → Import Markers** — select `_premiere.tsv`

---

## Configuration

All settings are controlled via `config.yaml`:

```yaml
transcription:
  language: "pt"       # Language code
  model: "base"        # tiny | base | small | medium | large-v3
  device: "auto"       # auto | cpu | cuda

retention:
  preset: "tiktok_viral"
  max_words_per_segment: 2

nlp:
  sensitivity: "medium"  # low | medium | high
  use_spacy: true
```

---

## Project Structure

```
autosub/
├── subtitle_generator.py   # Core transcription engine + lightweight CLI
├── autosub_pro.py          # Pro CLI — full retention editing pipeline
├── autosub_pro_gui.py      # Pro GUI with tabs and custom widgets
├── nlp_processor.py        # NLP keyword detection (spaCy / NLTK / rules)
├── style_generator.py      # Word-level styling and animation metadata
├── exporters.py            # Multi-format export (EDL, CapCut, Premiere, ASS)
├── utils.py                # Shared utilities (timestamp formatting)
├── config.yaml             # Default configuration
├── requirements.txt        # Python dependencies
├── AutoSub_Pro.bat         # Windows launcher — Pro GUI
├── tiktok_captions.bat     # Windows drag-and-drop TikTok subtitle generator
├── install.bat             # Windows auto-installer
└── create_shortcut.bat     # Creates a desktop shortcut for AutoSub Pro
```

---

## Troubleshooting

**`spaCy model not found`**
```bash
python -m spacy download pt_core_news_sm
```

**`FFmpeg not found`**
```bash
winget install ffmpeg   # Windows
brew install ffmpeg     # macOS
```

**Processing is slow**
- Switch to a smaller model: `--model tiny` or `--model base`
- Disable NLP: `--no-nlp`
- If you have an NVIDIA GPU, install CUDA support (see `requirements.txt`)

**`CUDA out of memory`**
- Use `--device cpu` to force CPU mode

---

## License

[MIT License](LICENSE)

---

## Credits

- [Faster-Whisper](https://github.com/guillaumekln/faster-whisper) by Guillaume Klein
- [OpenAI Whisper](https://github.com/openai/whisper)
- [spaCy](https://spacy.io/)
