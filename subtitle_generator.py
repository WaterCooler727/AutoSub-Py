#!/usr/bin/env python3
"""
AutoSub - Automatic Subtitle Generator
=======================================
Generates subtitles from video files using Faster-Whisper AI.
Supports multiple languages with Portuguese (Brazil) as default.

Author: AutoSub Project
License: MIT
"""

import argparse
import os
import sys
import time
import subprocess
from pathlib import Path
from typing import Optional, List, Tuple

from utils import format_timestamp

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Third-party imports
try:
    from faster_whisper import WhisperModel
except ImportError as e:
    raise ImportError(
        "faster-whisper não instalado. Execute: pip install faster-whisper"
    ) from e

try:
    from tqdm import tqdm
except ImportError as e:
    raise ImportError(
        "tqdm não instalado. Execute: pip install tqdm"
    ) from e


# =============================================================================
# CONFIGURATION
# =============================================================================

# Supported video formats
SUPPORTED_FORMATS = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv', '.wmv'}

# Available Whisper models (smallest to largest)
# tiny: fastest, lowest accuracy
# base: good balance for speed
# small: better accuracy, still fast
# medium: high accuracy, slower
# large-v3: best accuracy, slowest
AVAILABLE_MODELS = ['tiny', 'base', 'small', 'medium', 'large-v3']

# Default settings
DEFAULT_MODEL = 'base'
DEFAULT_LANGUAGE = 'pt'  # Portuguese
DEFAULT_MAX_WORDS = 10   # Maximum words per subtitle line


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================


def check_ffmpeg() -> bool:
    """
    Check if FFmpeg is installed and accessible.

    Returns:
        True if FFmpeg is available, False otherwise
    """
    try:
        subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def extract_audio(video_path: str, audio_path: str) -> bool:
    """
    Extract audio from video file using FFmpeg.

    Args:
        video_path: Path to input video file
        audio_path: Path for output audio file (WAV format)

    Returns:
        True if extraction successful, False otherwise
    """
    print(f"\n📤 Extracting audio from video...")

    try:
        # FFmpeg command to extract audio as 16kHz mono WAV (optimal for Whisper)
        cmd = [
            'ffmpeg',
            '-i', video_path,           # Input file
            '-vn',                       # No video
            '-acodec', 'pcm_s16le',     # PCM 16-bit encoding
            '-ar', '16000',             # 16kHz sample rate (Whisper requirement)
            '-ac', '1',                 # Mono channel
            '-y',                       # Overwrite output
            audio_path
        ]

        # Run FFmpeg with progress hidden
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(f"❌ FFmpeg error: {result.stderr}")
            return False

        print(f"✅ Audio extracted successfully")
        return True

    except Exception as e:
        print(f"❌ Error extracting audio: {e}")
        return False


def get_video_duration(video_path: str) -> Optional[float]:
    """
    Get video duration in seconds using FFprobe.

    Args:
        video_path: Path to video file

    Returns:
        Duration in seconds, or None if failed
    """
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
    except (ValueError, subprocess.CalledProcessError, FileNotFoundError):
        return None


# =============================================================================
# SUBTITLE GENERATION
# =============================================================================

class SubtitleGenerator:
    """
    Main class for generating subtitles from video files.
    Uses Faster-Whisper for transcription.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        language: str = DEFAULT_LANGUAGE,
        device: str = 'auto',
        compute_type: str = 'auto'
    ):
        """
        Initialize the subtitle generator.

        Args:
            model_name: Whisper model to use (tiny, base, small, medium, large-v3)
            language: Language code (e.g., 'pt' for Portuguese, 'en' for English)
            device: Device to use ('cpu', 'cuda', or 'auto')
            compute_type: Computation type ('int8', 'float16', 'float32', or 'auto')
        """
        self.model_name = model_name
        self.language = language
        self.device = device
        self.compute_type = compute_type
        self.model = None

    def load_model(self) -> bool:
        """
        Load the Whisper model into memory.

        Returns:
            True if model loaded successfully, False otherwise
        """
        print(f"\n🔄 Loading Whisper model '{self.model_name}'...")
        print("   (This may take a moment on first run as the model downloads)")

        try:
            # FIRST: Determine device (need to know this before choosing compute type)
            if self.device == 'auto':
                # Try CUDA first, fall back to CPU
                try:
                    import torch
                    device = 'cuda' if torch.cuda.is_available() else 'cpu'
                except ImportError:
                    device = 'cpu'
            else:
                device = self.device

            # THEN: Determine compute type based on actual device
            if self.compute_type == 'auto':
                # CPU only supports int8 efficiently, GPU can use float16
                compute = 'int8' if device == 'cpu' else 'float16'
            else:
                compute = self.compute_type

            print(f"   Device: {device}, Compute type: {compute}")

            # Load the model
            self.model = WhisperModel(
                self.model_name,
                device=device,
                compute_type=compute
            )

            print(f"✅ Model loaded successfully!")
            return True

        except Exception as e:
            print(f"❌ Error loading model: {e}")
            return False

    def transcribe(
        self,
        audio_path: str,
        word_timestamps: bool = False
    ) -> Tuple[List[dict], dict]:
        """
        Transcribe audio file to segments with timestamps.

        Args:
            audio_path: Path to audio file (WAV format recommended)
            word_timestamps: Whether to include word-level timestamps

        Returns:
            Tuple of (segments list, info dict)
        """
        if self.model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        print(f"\n🎤 Transcribing audio...")
        print(f"   Language: {self.language}")

        # Transcribe with Faster-Whisper
        segments_generator, info = self.model.transcribe(
            audio_path,
            language=self.language,
            word_timestamps=word_timestamps,
            vad_filter=True,  # Voice Activity Detection for better accuracy
            vad_parameters=dict(
                min_silence_duration_ms=500,  # Minimum silence to split segments
            )
        )

        # Convert generator to list with progress bar
        segments = []
        print(f"   Detected language: {info.language} (probability: {info.language_probability:.2%})")

        # Process segments
        for segment in tqdm(segments_generator, desc="   Processing", unit=" segments"):
            seg_data = {
                'id': segment.id,
                'start': segment.start,
                'end': segment.end,
                'text': segment.text.strip()
            }

            # Include word timestamps if requested
            if word_timestamps and segment.words:
                seg_data['words'] = [
                    {
                        'word': word.word,
                        'start': word.start,
                        'end': word.end,
                        'probability': word.probability
                    }
                    for word in segment.words
                ]

            segments.append(seg_data)

        print(f"✅ Transcription complete! Found {len(segments)} segments.")
        return segments, {'language': info.language, 'probability': info.language_probability}

    def segments_to_srt(
        self,
        segments: List[dict],
        max_words: int = DEFAULT_MAX_WORDS,
        text_format: str = 'normal'
    ) -> str:
        """
        Convert transcription segments to SRT format.

        Args:
            segments: List of transcription segments
            max_words: Maximum words per subtitle line (splits long segments)
            text_format: Text formatting ('normal', 'upper', 'title')

        Returns:
            SRT formatted string
        """
        srt_lines = []
        subtitle_index = 1

        for segment in segments:
            text = segment['text']

            # Apply text formatting
            if text_format == 'upper':
                text = text.upper()
            elif text_format == 'title':
                text = text.title()

            # Split long segments if needed
            words = text.split()

            if len(words) <= max_words:
                # Single subtitle entry
                start_time = format_timestamp(segment['start'])
                end_time = format_timestamp(segment['end'])

                srt_lines.append(f"{subtitle_index}")
                srt_lines.append(f"{start_time} --> {end_time}")
                srt_lines.append(text)
                srt_lines.append("")  # Blank line between entries

                subtitle_index += 1
            else:
                # Split into multiple subtitle entries
                # Calculate time per word for even distribution
                duration = segment['end'] - segment['start']
                time_per_word = duration / len(words)

                for i in range(0, len(words), max_words):
                    chunk_words = words[i:i + max_words]
                    chunk_text = ' '.join(chunk_words)

                    # Calculate timing for this chunk
                    chunk_start = segment['start'] + (i * time_per_word)
                    chunk_end = segment['start'] + ((i + len(chunk_words)) * time_per_word)

                    # Ensure we don't exceed original end time
                    if chunk_end > segment['end']:
                        chunk_end = segment['end']

                    start_time = format_timestamp(chunk_start)
                    end_time = format_timestamp(chunk_end)

                    srt_lines.append(f"{subtitle_index}")
                    srt_lines.append(f"{start_time} --> {end_time}")
                    srt_lines.append(chunk_text)
                    srt_lines.append("")

                    subtitle_index += 1

        return '\n'.join(srt_lines)

    def segments_to_text(self, segments: List[dict]) -> str:
        """
        Convert segments to plain text (no timestamps).

        Args:
            segments: List of transcription segments

        Returns:
            Plain text transcription
        """
        return '\n'.join(segment['text'] for segment in segments)

    def segments_to_word_srt(
        self,
        segments: List[dict],
        text_format: str = 'normal'
    ) -> str:
        """
        Create word-level SRT for animated captions (TikTok style).
        Each word gets its own subtitle entry.

        Args:
            segments: List of transcription segments with word timestamps
            text_format: Text formatting ('normal', 'upper', 'title')

        Returns:
            SRT formatted string with word-level timing
        """
        srt_lines = []
        subtitle_index = 1

        for segment in segments:
            if 'words' not in segment:
                # Fall back to segment-level if no word timestamps
                text = segment['text']
                if text_format == 'upper':
                    text = text.upper()
                elif text_format == 'title':
                    text = text.title()

                start_time = format_timestamp(segment['start'])
                end_time = format_timestamp(segment['end'])

                srt_lines.append(f"{subtitle_index}")
                srt_lines.append(f"{start_time} --> {end_time}")
                srt_lines.append(text)
                srt_lines.append("")
                subtitle_index += 1
                continue

            # Process each word
            for word_info in segment['words']:
                word = word_info['word'].strip()
                if not word:
                    continue

                # Apply formatting
                if text_format == 'upper':
                    word = word.upper()
                elif text_format == 'title':
                    word = word.title()

                start_time = format_timestamp(word_info['start'])
                end_time = format_timestamp(word_info['end'])

                srt_lines.append(f"{subtitle_index}")
                srt_lines.append(f"{start_time} --> {end_time}")
                srt_lines.append(word)
                srt_lines.append("")

                subtitle_index += 1

        return '\n'.join(srt_lines)


# =============================================================================
# FILE PROCESSING
# =============================================================================

def process_video(
    video_path: str,
    generator: SubtitleGenerator,
    output_dir: Optional[str] = None,
    max_words: int = DEFAULT_MAX_WORDS,
    text_format: str = 'normal',
    word_level: bool = False,
    plain_text: bool = False
) -> bool:
    """
    Process a single video file and generate subtitles.

    Args:
        video_path: Path to video file
        generator: SubtitleGenerator instance
        output_dir: Output directory (default: same as video)
        max_words: Maximum words per subtitle line
        text_format: Text formatting option
        word_level: Generate word-level timestamps
        plain_text: Also generate plain text file

    Returns:
        True if successful, False otherwise
    """
    video_path = Path(video_path)

    # Validate input file
    if not video_path.exists():
        print(f"❌ Error: File not found: {video_path}")
        return False

    if video_path.suffix.lower() not in SUPPORTED_FORMATS:
        print(f"❌ Error: Unsupported format: {video_path.suffix}")
        print(f"   Supported formats: {', '.join(SUPPORTED_FORMATS)}")
        return False

    print(f"\n{'='*60}")
    print(f"📹 Processing: {video_path.name}")
    print(f"{'='*60}")

    # Setup output paths
    if output_dir:
        output_base = Path(output_dir) / video_path.stem
    else:
        output_base = video_path.parent / video_path.stem

    srt_path = str(output_base) + '.srt'
    txt_path = str(output_base) + '.txt'
    audio_path = str(output_base) + '_temp_audio.wav'

    try:
        # Step 1: Extract audio
        if not extract_audio(str(video_path), audio_path):
            return False

        # Step 2: Transcribe audio
        start_time = time.time()
        segments, info = generator.transcribe(audio_path, word_timestamps=word_level)
        transcribe_time = time.time() - start_time

        if not segments:
            print("⚠️ Warning: No speech detected in video")
            return False

        # Step 3: Generate SRT file
        print(f"\n📝 Generating subtitles...")

        if word_level:
            srt_content = generator.segments_to_word_srt(segments, text_format)
            print("   Mode: Word-level timestamps (TikTok style)")
        else:
            srt_content = generator.segments_to_srt(segments, max_words, text_format)
            print(f"   Mode: Segment-level (max {max_words} words per line)")

        # Save SRT file
        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        print(f"✅ SRT saved: {srt_path}")

        # Step 4: Generate plain text if requested
        if plain_text:
            txt_content = generator.segments_to_text(segments)
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(txt_content)
            print(f"✅ Text saved: {txt_path}")

        # Print summary
        video_duration = get_video_duration(str(video_path))
        print(f"\n📊 Summary:")
        print(f"   Segments: {len(segments)}")
        print(f"   Processing time: {transcribe_time:.1f}s")
        if video_duration:
            ratio = video_duration / transcribe_time
            print(f"   Speed: {ratio:.1f}x realtime")

        return True

    except Exception as e:
        print(f"❌ Error processing video: {e}")
        return False

    finally:
        # Cleanup temporary audio file
        if os.path.exists(audio_path):
            os.remove(audio_path)


def process_batch(
    paths: List[str],
    generator: SubtitleGenerator,
    **kwargs
) -> Tuple[int, int]:
    """
    Process multiple video files.

    Args:
        paths: List of video file paths
        generator: SubtitleGenerator instance
        **kwargs: Additional arguments for process_video

    Returns:
        Tuple of (successful count, failed count)
    """
    success_count = 0
    fail_count = 0

    print(f"\n🎬 Batch processing {len(paths)} file(s)...")

    for i, path in enumerate(paths, 1):
        print(f"\n[{i}/{len(paths)}]", end="")

        if process_video(path, generator, **kwargs):
            success_count += 1
        else:
            fail_count += 1

    return success_count, fail_count


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def create_parser() -> argparse.ArgumentParser:
    """Create and configure argument parser."""

    parser = argparse.ArgumentParser(
        description='AutoSub - Automatic Subtitle Generator using Whisper AI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python subtitle_generator.py video.mp4
  python subtitle_generator.py video.mp4 -l en
  python subtitle_generator.py video.mp4 --model small --word-level
  python subtitle_generator.py *.mp4 --output ./subtitles/
  python subtitle_generator.py video.mp4 --max-words 5 --format upper

Supported Languages:
  pt - Portuguese (default)    en - English
  es - Spanish                 fr - French
  de - German                  it - Italian
  ja - Japanese                ko - Korean
  zh - Chinese                 ru - Russian
  (and many more - Whisper supports 99 languages)
        """
    )

    # Required arguments
    parser.add_argument(
        'input',
        nargs='+',
        help='Video file(s) to process (supports wildcards)'
    )

    # Model options
    parser.add_argument(
        '-m', '--model',
        choices=AVAILABLE_MODELS,
        default=DEFAULT_MODEL,
        help=f'Whisper model to use (default: {DEFAULT_MODEL})'
    )

    # Language options
    parser.add_argument(
        '-l', '--language',
        default=DEFAULT_LANGUAGE,
        help=f'Language code for transcription (default: {DEFAULT_LANGUAGE})'
    )

    # Output options
    parser.add_argument(
        '-o', '--output',
        help='Output directory for subtitle files'
    )

    parser.add_argument(
        '-t', '--text',
        action='store_true',
        help='Also generate plain text transcription'
    )

    # Subtitle formatting
    parser.add_argument(
        '--max-words',
        type=int,
        default=DEFAULT_MAX_WORDS,
        help=f'Maximum words per subtitle line (default: {DEFAULT_MAX_WORDS})'
    )

    parser.add_argument(
        '--format',
        choices=['normal', 'upper', 'title'],
        default='normal',
        help='Text formatting: normal, upper (ALL CAPS), or title (Title Case)'
    )

    parser.add_argument(
        '-w', '--word-level',
        action='store_true',
        help='Generate word-level timestamps (TikTok-style captions)'
    )

    # Device options
    parser.add_argument(
        '--device',
        choices=['auto', 'cpu', 'cuda'],
        default='auto',
        help='Device to use for processing (default: auto)'
    )

    parser.add_argument(
        '--compute-type',
        choices=['auto', 'int8', 'float16', 'float32'],
        default='auto',
        help='Compute type for model (default: auto)'
    )

    return parser


def main():
    """Main entry point for the CLI."""

    # Print banner
    print("""
╔═══════════════════════════════════════════════════════════╗
║           AutoSub - Automatic Subtitle Generator          ║
║              Powered by Faster-Whisper AI                 ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Parse arguments
    parser = create_parser()
    args = parser.parse_args()

    # Check FFmpeg
    print("🔍 Checking dependencies...")
    if not check_ffmpeg():
        print("❌ Error: FFmpeg not found!")
        print("   Please install FFmpeg:")
        print("   - Windows: choco install ffmpeg  OR  winget install ffmpeg")
        print("   - macOS: brew install ffmpeg")
        print("   - Linux: sudo apt install ffmpeg")
        sys.exit(1)
    print("✅ FFmpeg found")

    # Validate output directory
    if args.output:
        output_path = Path(args.output)
        if not output_path.exists():
            output_path.mkdir(parents=True)
            print(f"📁 Created output directory: {args.output}")

    # Expand wildcards and validate input files
    from glob import glob
    input_files = []
    for pattern in args.input:
        matches = glob(pattern)
        if matches:
            input_files.extend(matches)
        else:
            print(f"⚠️ Warning: No files match pattern: {pattern}")

    if not input_files:
        print("❌ Error: No valid input files found")
        sys.exit(1)

    # Initialize generator
    generator = SubtitleGenerator(
        model_name=args.model,
        language=args.language,
        device=args.device,
        compute_type=args.compute_type
    )

    # Load model
    if not generator.load_model():
        sys.exit(1)

    # Process files
    start_time = time.time()

    if len(input_files) == 1:
        # Single file
        success = process_video(
            input_files[0],
            generator,
            output_dir=args.output,
            max_words=args.max_words,
            text_format=args.format,
            word_level=args.word_level,
            plain_text=args.text
        )

        if not success:
            sys.exit(1)
    else:
        # Batch processing
        success_count, fail_count = process_batch(
            input_files,
            generator,
            output_dir=args.output,
            max_words=args.max_words,
            text_format=args.format,
            word_level=args.word_level,
            plain_text=args.text
        )

        print(f"\n{'='*60}")
        print(f"📊 Batch Complete: {success_count} succeeded, {fail_count} failed")

    # Final summary
    total_time = time.time() - start_time
    print(f"\n✨ Total time: {total_time:.1f} seconds")
    print("🎉 Done!")


if __name__ == '__main__':
    main()
