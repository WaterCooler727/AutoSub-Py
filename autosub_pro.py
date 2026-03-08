#!/usr/bin/env python3
"""
AutoSub Pro - Advanced Subtitle Generator with Retention Editing
=================================================================
Professional subtitle generation with NLP keyword detection,
styling metadata, and export to multiple video editing formats.

Features:
- Word-level timestamps optimized for retention editing
- NLP-based keyword detection (Portuguese)
- Styling metadata (colors, animations, sizes)
- Export to DaVinci Resolve, CapCut, Premiere Pro
- Batch processing with reports
- Quality assurance checks
"""

import argparse
import json
import os
import sys
import time
import yaml
from pathlib import Path
from typing import Dict, List
from datetime import datetime

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Import base subtitle generator
from subtitle_generator import (
    SubtitleGenerator,
    extract_audio,
    check_ffmpeg,
    get_video_duration,
    SUPPORTED_FORMATS,
    AVAILABLE_MODELS
)
from utils import format_timestamp

# Import Pro modules
from nlp_processor import NLPProcessor, EmphasisLevel
from style_generator import StyleGenerator, StylePreset, StyledSegment
from exporters import (
    DaVinciExporter,
    FusionTextPlusExporter,
    CapCutExporter,
    PremiereExporter,
    GenericExporter,
)

# =============================================================================
# CONFIGURATION
# =============================================================================

DEFAULT_CONFIG = {
    'transcription': {
        'language': 'pt',
        'model': 'base',
        'device': 'auto',
        'word_timestamps': True,
        'vad_filter': True,
    },
    'retention': {
        'enabled': True,
        'preset': 'tiktok_viral',
        'max_words_per_segment': 2,
        'segment_duration': {'min': 0.4, 'max': 0.8},
        'ideal_wps': 2.5,
    },
    'nlp': {
        'enabled': True,
        'sensitivity': 'medium',
        'use_spacy': True,
        'keyword_categories': {
            'emphasis':  {'enabled': True, 'color': '#FFFF00', 'size': 'large'},
            'strong':    {'enabled': True, 'color': '#FF6600', 'size': 'large'},
            'emotion':   {'enabled': True, 'color': '#FF0000', 'size': 'large'},
            'name':      {'enabled': True, 'color': '#FF00FF', 'size': 'extra-large'},
            'number':    {'enabled': True, 'color': '#00FFFF', 'size': 'normal'},
            'highlight': {'enabled': True, 'color': '#00FF00', 'size': 'normal'},
        },
    },
    'styling': {
        'metadata_enabled': True,
    },
    'output': {
        'standard_srt': True,
        'styled_srt': True,
        'keywords_list': True,
        'report_json': True,
        'plain_text': False,
        'exports': {
            'davinci_resolve': True,
            'fusion_textplus': True,
            'capcut': True,
            'premiere': True,
            'ass_subtitles': True,
        }
    },
    'quality': {
        'enabled': True,
        'max_words_warning': 3,
        'min_duration_warning': 0.3,
        'confidence_threshold': 0.7,
    },
    'performance': {
        'cache_enabled': True,
        'progress_bar': True,
        'show_eta': True,
    }
}


def load_config(config_path: str = None) -> Dict:
    """Load configuration from YAML file or use defaults."""
    config = DEFAULT_CONFIG.copy()

    if config_path and os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f)
                if user_config:
                    # Deep merge
                    for key, value in user_config.items():
                        if key in config and isinstance(value, dict):
                            config[key].update(value)
                        else:
                            config[key] = value
            print(f"   Config loaded from: {config_path}")
        except Exception as e:
            print(f"   Warning: Could not load config: {e}")

    return config


def get_preset(preset_name: str) -> Dict:
    """Get style preset by name."""
    presets = {
        'tiktok_viral': StylePreset.TIKTOK_VIRAL,
        'youtube_shorts': StylePreset.YOUTUBE_SHORTS,
        'instagram_reels': StylePreset.INSTAGRAM_REELS,
        'minimal': StylePreset.MINIMAL,
    }
    return presets.get(preset_name.lower(), StylePreset.TIKTOK_VIRAL)


# =============================================================================
# AUTOSUB PRO CLASS
# =============================================================================

class AutoSubPro:
    """
    Advanced subtitle generator with retention editing features.
    """

    def __init__(self, config: Dict = None, config_path: str = None):
        """
        Initialize AutoSub Pro.

        Args:
            config: Configuration dictionary
            config_path: Path to config.yaml file
        """
        self.config = config or load_config(config_path)

        # Initialize components
        self.transcriber = None
        self.nlp_processor = None
        self.style_generator = None

        self._initialized = False

    def initialize(self) -> bool:
        """Initialize all components."""
        print("\n[AutoSub Pro] Initializing...")

        # Check FFmpeg
        if not check_ffmpeg():
            print("   ERROR: FFmpeg not found!")
            return False
        print("   FFmpeg: OK")

        # Initialize transcriber
        trans_config = self.config['transcription']
        self.transcriber = SubtitleGenerator(
            model_name=trans_config['model'],
            language=trans_config['language'],
            device=trans_config['device'],
            compute_type='auto'
        )

        if not self.transcriber.load_model():
            return False

        # Initialize NLP processor
        kw_categories = self.config['nlp'].get('keyword_categories', {})
        if self.config['nlp']['enabled']:
            self.nlp_processor = NLPProcessor(
                language=trans_config['language'],
                sensitivity=self.config['nlp']['sensitivity'],
                use_spacy=self.config['nlp']['use_spacy'],
                keyword_categories=kw_categories
            )

        # Initialize style generator
        if self.config['retention']['enabled']:
            preset = get_preset(self.config['retention']['preset'])
            # Override preset with config values
            preset['max_words'] = self.config['retention']['max_words_per_segment']
            preset['min_duration'] = self.config['retention']['segment_duration']['min']
            preset['max_duration'] = self.config['retention']['segment_duration']['max']

            self.style_generator = StyleGenerator(
                preset=preset,
                nlp_processor=self.nlp_processor,
                keyword_categories=kw_categories
            )

        self._initialized = True
        print("   Initialization complete!")
        return True

    def process_video(
        self,
        video_path: str,
        output_dir: str = None
    ) -> Dict:
        """
        Process a single video file.

        Args:
            video_path: Path to video file
            output_dir: Output directory (default: same as video)

        Returns:
            Dictionary with results and statistics
        """
        if not self._initialized:
            if not self.initialize():
                return {'success': False, 'error': 'Initialization failed'}

        video_path = Path(video_path)
        if not video_path.exists():
            return {'success': False, 'error': f'File not found: {video_path}'}

        if video_path.suffix.lower() not in SUPPORTED_FORMATS:
            return {'success': False, 'error': f'Unsupported format: {video_path.suffix}'}

        print(f"\n{'='*60}")
        print(f"Processing: {video_path.name}")
        print(f"{'='*60}")

        start_time = time.time()

        # Setup output paths
        if output_dir:
            output_base = Path(output_dir) / video_path.stem
        else:
            output_base = video_path.parent / video_path.stem

        audio_path = str(output_base) + '_temp_audio.wav'

        try:
            # Step 1: Extract audio
            print("\n[1/5] Extracting audio...")
            if not extract_audio(str(video_path), audio_path):
                return {'success': False, 'error': 'Audio extraction failed'}

            # Step 2: Transcribe
            print("\n[2/5] Transcribing audio...")
            segments, info = self.transcriber.transcribe(
                audio_path,
                word_timestamps=self.config['transcription']['word_timestamps']
            )

            if not segments:
                return {'success': False, 'error': 'No speech detected'}

            # Step 3: Apply retention editing
            print("\n[3/5] Applying retention editing...")
            styled_segments = []

            if self.style_generator and self.config['retention']['enabled']:
                for seg in segments:
                    styled = self.style_generator.process_segment(
                        seg['text'],
                        seg['start'],
                        seg['end'],
                        index=len(styled_segments) + 1
                    )
                    styled_segments.extend(styled)
                print(f"   Created {len(styled_segments)} styled segments from {len(segments)} original")
            else:
                # Convert to styled segments without NLP
                for i, seg in enumerate(segments, 1):
                    styled_segments.append(StyledSegment(
                        index=i,
                        start_time=seg['start'],
                        end_time=seg['end'],
                        words=[],
                        raw_text=seg['text']
                    ))

            # Step 4: Quality assurance
            print("\n[4/5] Quality assurance checks...")
            qa_issues = self._run_qa_checks(styled_segments)
            if qa_issues:
                print(f"   Found {len(qa_issues)} potential issues")
                for issue in qa_issues[:5]:
                    print(f"   - {issue}")

            # Step 5: Generate outputs
            print("\n[5/5] Generating output files...")
            outputs = self._generate_outputs(styled_segments, str(output_base), str(video_path))

            # Calculate statistics
            video_duration = get_video_duration(str(video_path)) or 0
            processing_time = time.time() - start_time

            # Generate report
            report = self._generate_report(
                styled_segments,
                video_duration,
                processing_time,
                qa_issues,
                outputs
            )

            # Save report
            if self.config['output']['report_json']:
                report_path = str(output_base) + '_report.json'
                with open(report_path, 'w', encoding='utf-8') as f:
                    json.dump(report, f, indent=2, ensure_ascii=False)
                outputs['report'] = report_path

            # Print summary
            self._print_summary(report)

            return {
                'success': True,
                'outputs': outputs,
                'report': report
            }

        except Exception as e:
            import traceback
            return {
                'success': False,
                'error': str(e),
                'traceback': traceback.format_exc()
            }

        finally:
            # Cleanup
            if os.path.exists(audio_path):
                os.remove(audio_path)

    def _run_qa_checks(self, segments: List[StyledSegment]) -> List[str]:
        """Run quality assurance checks."""
        issues = []
        qa_config = self.config['quality']

        if not qa_config['enabled']:
            return issues

        for seg in segments:
            words = seg.raw_text.split()

            # Check word count
            if len(words) > qa_config['max_words_warning']:
                issues.append(f"Segment {seg.index}: {len(words)} words (max: {qa_config['max_words_warning']})")

            # Check duration
            duration = seg.end_time - seg.start_time
            if duration < qa_config['min_duration_warning']:
                issues.append(f"Segment {seg.index}: {duration:.2f}s duration (min: {qa_config['min_duration_warning']}s)")

        return issues

    def _generate_outputs(
        self,
        segments: List[StyledSegment],
        output_base: str,
        video_path: str
    ) -> Dict[str, str]:
        """Generate all output files."""
        outputs = {}
        out_config = self.config['output']

        # Standard SRT
        if out_config['standard_srt']:
            srt_path = output_base + '.srt'
            srt_content = self.style_generator.generate_standard_srt(segments) if self.style_generator else self._basic_srt(segments)
            with open(srt_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            outputs['srt'] = srt_path
            print(f"   SRT: {Path(srt_path).name}")

        # Styled SRT
        if out_config['styled_srt'] and self.style_generator:
            styled_path = output_base + '_styled.srt'
            with open(styled_path, 'w', encoding='utf-8') as f:
                f.write(self.style_generator.generate_styled_srt(segments))
            outputs['styled_srt'] = styled_path
            print(f"   Styled SRT: {Path(styled_path).name}")

        # Keywords list
        if out_config['keywords_list'] and self.style_generator:
            keywords_path = output_base + '_keywords.txt'
            with open(keywords_path, 'w', encoding='utf-8') as f:
                f.write(self.style_generator.generate_keywords_list(segments))
            outputs['keywords'] = keywords_path
            print(f"   Keywords: {Path(keywords_path).name}")

        # Plain text
        if out_config['plain_text']:
            txt_path = output_base + '.txt'
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(seg.raw_text for seg in segments))
            outputs['txt'] = txt_path
            print(f"   Text: {Path(txt_path).name}")

        # Video editor exports
        exports = out_config.get('exports', {})
        video_duration = get_video_duration(video_path)

        if exports.get('davinci_resolve'):
            edl_path = output_base + '_davinci.edl'
            with open(edl_path, 'w', encoding='utf-8') as f:
                f.write(DaVinciExporter.generate_edl_markers(segments))
            outputs['davinci_edl'] = edl_path
            print(f"   DaVinci EDL: {Path(edl_path).name}")

        if exports.get('capcut'):
            capcut_path = output_base + '_capcut.json'
            with open(capcut_path, 'w', encoding='utf-8') as f:
                f.write(CapCutExporter.generate_capcut_json(segments, video_duration))
            outputs['capcut'] = capcut_path
            print(f"   CapCut: {Path(capcut_path).name}")

        if exports.get('premiere'):
            premiere_path = output_base + '_premiere.tsv'
            with open(premiere_path, 'w', encoding='utf-8') as f:
                f.write(PremiereExporter.generate_premiere_markers(segments))
            outputs['premiere'] = premiere_path
            print(f"   Premiere: {Path(premiere_path).name}")

        if exports.get('ass_subtitles'):
            ass_path = output_base + '.ass'
            with open(ass_path, 'w', encoding='utf-8') as f:
                f.write(GenericExporter.generate_ass(segments))
            outputs['ass'] = ass_path
            print(f"   ASS: {Path(ass_path).name}")

        if exports.get('fusion_textplus'):
            comp_path = output_base + '_textplus.comp'
            with open(comp_path, 'w', encoding='utf-8') as f:
                f.write(FusionTextPlusExporter.generate_fusion_comp(segments))
            outputs['fusion_comp'] = comp_path
            print(f"   Fusion Text+: {Path(comp_path).name}")

            script_path = output_base + '_resolve_script.py'
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(FusionTextPlusExporter.generate_resolve_script(segments))
            outputs['resolve_script'] = script_path
            print(f"   Resolve Script: {Path(script_path).name}")

        return outputs

    def _basic_srt(self, segments: List[StyledSegment]) -> str:
        """Generate basic SRT without style generator."""
        lines = []
        for seg in segments:
            start = self._format_timestamp(seg.start_time)
            end = self._format_timestamp(seg.end_time)
            lines.extend([str(seg.index), f"{start} --> {end}", seg.raw_text, ""])
        return "\n".join(lines)

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to SRT timestamp."""
        return format_timestamp(seconds)

    def _generate_report(
        self,
        segments: List[StyledSegment],
        video_duration: float,
        processing_time: float,
        qa_issues: List[str],
        outputs: Dict[str, str]
    ) -> Dict:
        """Generate statistics report."""
        total_words = sum(len(seg.raw_text.split()) for seg in segments)
        emphasis_words = sum(1 for seg in segments for w in seg.words if w.emphasis)

        # Calculate retention score
        retention_data = []
        if self.nlp_processor:
            for seg in segments:
                retention_data.append({
                    'text': seg.raw_text,
                    'start': seg.start_time,
                    'end': seg.end_time
                })
            retention = self.nlp_processor.calculate_retention_score(retention_data)
        else:
            retention = {'score': 0, 'issues': [], 'recommendation': 'N/A'}

        return {
            'generated_at': datetime.now().isoformat(),
            'video_duration': round(video_duration, 2),
            'processing_time': round(processing_time, 2),
            'speed_ratio': round(video_duration / processing_time, 1) if processing_time > 0 else 0,
            'statistics': {
                'total_segments': len(segments),
                'total_words': total_words,
                'emphasis_words': emphasis_words,
                'emphasis_percentage': round(emphasis_words / total_words * 100, 1) if total_words else 0,
                'avg_words_per_segment': round(total_words / len(segments), 2) if segments else 0,
                'words_per_second': round(total_words / video_duration, 2) if video_duration else 0,
            },
            'retention': {
                'score': retention['score'],
                'issues': retention.get('issues', []),
                'recommendation': retention.get('recommendation', ''),
            },
            'quality': {
                'issues_found': len(qa_issues),
                'issues': qa_issues[:10],
            },
            'outputs': list(outputs.keys()),
            'config': {
                'model': self.config['transcription']['model'],
                'language': self.config['transcription']['language'],
                'preset': self.config['retention']['preset'],
            }
        }

    def _print_summary(self, report: Dict):
        """Print processing summary."""
        print(f"\n{'='*60}")
        print("SUMMARY")
        print(f"{'='*60}")
        print(f"Processing time: {report['processing_time']}s ({report['speed_ratio']}x realtime)")
        print(f"Segments: {report['statistics']['total_segments']}")
        print(f"Total words: {report['statistics']['total_words']}")
        print(f"Emphasis words: {report['statistics']['emphasis_words']} ({report['statistics']['emphasis_percentage']}%)")
        print(f"Retention score: {report['retention']['score']:.0f}/100")
        if report['retention']['recommendation']:
            print(f"Recommendation: {report['retention']['recommendation']}")
        print(f"QA issues: {report['quality']['issues_found']}")
        print(f"{'='*60}")


# =============================================================================
# BATCH PROCESSING
# =============================================================================

def process_batch(
    input_paths: List[str],
    output_dir: str = None,
    config: Dict = None
) -> Dict:
    """
    Process multiple video files.

    Args:
        input_paths: List of video file paths
        output_dir: Output directory
        config: Configuration dictionary

    Returns:
        Batch processing results
    """
    processor = AutoSubPro(config=config)
    if not processor.initialize():
        return {'success': False, 'error': 'Initialization failed'}

    results = []
    success_count = 0
    fail_count = 0

    print(f"\n[Batch] Processing {len(input_paths)} files...")

    for i, path in enumerate(input_paths, 1):
        print(f"\n[{i}/{len(input_paths)}] {Path(path).name}")

        result = processor.process_video(path, output_dir)
        results.append({
            'file': path,
            'success': result['success'],
            'error': result.get('error'),
        })

        if result['success']:
            success_count += 1
        else:
            fail_count += 1
            print(f"   ERROR: {result.get('error')}")

    # Generate batch summary
    summary = {
        'total_files': len(input_paths),
        'success': success_count,
        'failed': fail_count,
        'results': results
    }

    print(f"\n{'='*60}")
    print(f"BATCH COMPLETE: {success_count} succeeded, {fail_count} failed")
    print(f"{'='*60}")

    return summary


# =============================================================================
# CLI INTERFACE
# =============================================================================

def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        description='AutoSub Pro - Advanced Subtitle Generator with Retention Editing',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python autosub_pro.py video.mp4
  python autosub_pro.py video.mp4 --preset tiktok_viral
  python autosub_pro.py video.mp4 --config config.yaml
  python autosub_pro.py *.mp4 --batch --output ./subtitles/

Presets:
  tiktok_viral    - Optimized for TikTok (1-2 words, bounce animations)
  youtube_shorts  - Optimized for YouTube Shorts (2-3 words, fade animations)
  instagram_reels - Optimized for Instagram Reels (colorful, slide animations)
  minimal         - Basic subtitles without effects
        """
    )

    parser.add_argument('input', nargs='+', help='Video file(s) to process')
    parser.add_argument('-o', '--output', help='Output directory')
    parser.add_argument('-c', '--config', help='Path to config.yaml')
    parser.add_argument('-l', '--language', default='pt', help='Language code (default: pt)')
    parser.add_argument('-m', '--model', default='base', choices=AVAILABLE_MODELS, help='Whisper model')
    parser.add_argument('-p', '--preset', default='tiktok_viral',
                       choices=['tiktok_viral', 'youtube_shorts', 'instagram_reels', 'minimal'],
                       help='Style preset')
    parser.add_argument('--max-words', type=int, default=2, help='Max words per segment')
    parser.add_argument('--no-nlp', action='store_true', help='Disable NLP keyword detection')
    parser.add_argument('--no-exports', action='store_true', help='Disable video editor exports')
    parser.add_argument('--batch', action='store_true', help='Batch processing mode')

    return parser


def main():
    """Main entry point."""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║               AutoSub Pro - Retention Edition             ║
    ║          Advanced Subtitle Generator with NLP             ║
    ╚═══════════════════════════════════════════════════════════╝
    """)

    parser = create_parser()
    args = parser.parse_args()

    # Build config from arguments
    config = load_config(args.config)
    config['transcription']['language'] = args.language
    config['transcription']['model'] = args.model
    config['retention']['preset'] = args.preset
    config['retention']['max_words_per_segment'] = args.max_words
    config['nlp']['enabled'] = not args.no_nlp

    if args.no_exports:
        config['output']['exports'] = {}

    # Expand wildcards
    from glob import glob
    input_files = []
    for pattern in args.input:
        matches = glob(pattern)
        if matches:
            input_files.extend(matches)
        else:
            print(f"Warning: No files match: {pattern}")

    if not input_files:
        print("Error: No input files found")
        sys.exit(1)

    # Process
    if args.batch or len(input_files) > 1:
        result = process_batch(input_files, args.output, config)
    else:
        processor = AutoSubPro(config=config)
        result = processor.process_video(input_files[0], args.output)

    if not result.get('success', False):
        sys.exit(1)

    print("\nDone!")


if __name__ == '__main__':
    main()
