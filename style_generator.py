#!/usr/bin/env python3
"""
Style Generator - Retention Editing Styles for AutoSub Pro
============================================================
Generates styled subtitles with animations, colors, and sizes
optimized for TikTok/YouTube Shorts retention editing.
"""

import json
import re
from typing import List, Dict
from dataclasses import dataclass
from enum import Enum

from nlp_processor import NLPProcessor, AnalyzedWord, EmphasisLevel, EmphasisType
from utils import format_timestamp


class AnimationType(Enum):
    """Available animation types"""
    NONE = "none"
    POP = "pop"           # Scale up quickly
    BOUNCE = "bounce"     # Bounce effect
    SHAKE = "shake"       # Shake/vibrate
    FADE = "fade"         # Fade in
    SLIDE = "slide"       # Slide from direction
    ZOOM = "zoom"         # Zoom in
    GLOW = "glow"         # Glow effect
    TYPEWRITER = "typewriter"  # Letter by letter


@dataclass
class StyledWord:
    """A word with styling metadata"""
    text: str
    start_time: float
    end_time: float
    color: str = "#FFFFFF"
    size: str = "normal"          # normal, large, extra-large
    animation: str = "none"
    emphasis: bool = False
    position: str = "center"      # top, center, bottom
    font_weight: str = "normal"   # normal, bold
    outline: bool = True
    outline_color: str = "#000000"


@dataclass
class StyledSegment:
    """A subtitle segment with full styling"""
    index: int
    start_time: float
    end_time: float
    words: List[StyledWord]
    raw_text: str
    retention_score: float = 100.0


class StylePreset:
    """Predefined style presets"""

    TIKTOK_VIRAL = {
        "name": "TikTok Viral",
        "default_color": "#FFFFFF",
        "emphasis_color": "#FFFF00",
        "strong_color": "#FF6600",
        "emotion_color": "#FF0000",
        "default_size": "large",
        "emphasis_size": "extra-large",
        "default_animation": "pop",
        "emphasis_animation": "bounce",
        "position": "center",
        "font_weight": "bold",
        "outline": True,
        "max_words": 2,
        "min_duration": 0.4,
        "max_duration": 0.8,
    }

    YOUTUBE_SHORTS = {
        "name": "YouTube Shorts",
        "default_color": "#FFFFFF",
        "emphasis_color": "#00FF00",
        "strong_color": "#00BFFF",
        "emotion_color": "#FF69B4",
        "default_size": "large",
        "emphasis_size": "extra-large",
        "default_animation": "fade",
        "emphasis_animation": "pop",
        "position": "bottom",
        "font_weight": "bold",
        "outline": True,
        "max_words": 3,
        "min_duration": 0.5,
        "max_duration": 1.0,
    }

    INSTAGRAM_REELS = {
        "name": "Instagram Reels",
        "default_color": "#FFFFFF",
        "emphasis_color": "#E1306C",  # Instagram pink
        "strong_color": "#F77737",     # Instagram orange
        "emotion_color": "#C13584",    # Instagram purple
        "default_size": "normal",
        "emphasis_size": "large",
        "default_animation": "slide",
        "emphasis_animation": "bounce",
        "position": "center",
        "font_weight": "normal",
        "outline": True,
        "max_words": 2,
        "min_duration": 0.4,
        "max_duration": 0.7,
    }

    MINIMAL = {
        "name": "Minimal",
        "default_color": "#FFFFFF",
        "emphasis_color": "#FFFFFF",
        "strong_color": "#FFFFFF",
        "emotion_color": "#FFFFFF",
        "default_size": "normal",
        "emphasis_size": "normal",
        "default_animation": "none",
        "emphasis_animation": "none",
        "position": "bottom",
        "font_weight": "normal",
        "outline": True,
        "max_words": 5,
        "min_duration": 0.5,
        "max_duration": 2.0,
    }


class StyleGenerator:
    """
    Generates styled subtitles optimized for retention editing.
    """

    # Maps EmphasisType to keyword_categories keys
    _TYPE_TO_CATEGORY = {
        EmphasisType.EMPHASIS: "emphasis",
        EmphasisType.STRONG: "strong",
        EmphasisType.EMOTION: "emotion",
        EmphasisType.NAME: "name",
        EmphasisType.NUMBER: "number",
        EmphasisType.HIGHLIGHT: "highlight",
    }

    def __init__(
        self,
        preset: Dict = None,
        nlp_processor: NLPProcessor = None,
        config: Dict = None,
        keyword_categories: dict = None
    ):
        """
        Initialize style generator.

        Args:
            preset: Style preset dictionary (or use StylePreset.TIKTOK_VIRAL)
            nlp_processor: NLPProcessor instance for keyword detection
            config: Additional configuration options
            keyword_categories: Per-category config (enabled, color, size)
        """
        self.preset = preset or StylePreset.TIKTOK_VIRAL
        self.nlp = nlp_processor or NLPProcessor()
        self.config = config or {}
        self.keyword_categories = keyword_categories or {}

        # Extract settings from preset
        self.max_words = self.preset.get('max_words', 2)
        self.min_duration = self.preset.get('min_duration', 0.4)
        self.max_duration = self.preset.get('max_duration', 0.8)

    def style_word(self, word: str, analyzed: AnalyzedWord = None) -> Dict:
        """
        Get styling for a single word.

        Args:
            word: The word text
            analyzed: NLP analysis of the word (optional)

        Returns:
            Dictionary with styling information
        """
        if analyzed is None:
            analyzed = self.nlp.analyze_word(word)

        # Check if user has a custom color/size for this category
        cat_key = self._TYPE_TO_CATEGORY.get(analyzed.emphasis_type)
        cat_cfg = self.keyword_categories.get(cat_key, {}) if cat_key else {}

        # Determine color (user override takes priority)
        if cat_cfg.get('color'):
            color = cat_cfg['color']
        elif analyzed.emphasis_type == EmphasisType.EMOTION:
            color = self.preset.get('emotion_color', '#FF0000')
        elif analyzed.emphasis_type == EmphasisType.STRONG:
            color = self.preset.get('strong_color', '#FF6600')
        elif analyzed.emphasis_level != EmphasisLevel.NONE:
            color = self.preset.get('emphasis_color', '#FFFF00')
        else:
            color = self.preset.get('default_color', '#FFFFFF')

        # Determine size (user override takes priority)
        if cat_cfg.get('size'):
            size = cat_cfg['size']
        elif analyzed.emphasis_level in [EmphasisLevel.HIGH, EmphasisLevel.EXTREME]:
            size = self.preset.get('emphasis_size', 'extra-large')
        elif analyzed.emphasis_level == EmphasisLevel.MEDIUM:
            size = "large"
        else:
            size = self.preset.get('default_size', 'normal')

        # Determine animation
        if analyzed.emphasis_level != EmphasisLevel.NONE:
            animation = analyzed.animation_suggestion
            if animation == "none":
                animation = self.preset.get('emphasis_animation', 'pop')
        else:
            animation = self.preset.get('default_animation', 'none')

        return {
            'color': color,
            'size': size,
            'animation': animation,
            'emphasis': analyzed.emphasis_level != EmphasisLevel.NONE,
            'font_weight': 'bold' if analyzed.emphasis_level != EmphasisLevel.NONE else self.preset.get('font_weight', 'normal'),
            'position': self.preset.get('position', 'center'),
            'outline': self.preset.get('outline', True),
        }

    def process_segment(
        self,
        text: str,
        start_time: float,
        end_time: float,
        index: int = 1
    ) -> List[StyledSegment]:
        """
        Process a subtitle segment into styled word-level segments.

        Args:
            text: Segment text
            start_time: Start time in seconds
            end_time: End time in seconds
            index: Starting segment index

        Returns:
            List of StyledSegment objects
        """
        words = text.split()
        if not words:
            return []

        duration = end_time - start_time
        total_chars = sum(len(w) for w in words)

        # Analyze all words
        analyzed_words = self.nlp.analyze_text(text)

        # Create word-level segments
        segments = []
        current_time = start_time
        word_idx = 0

        while word_idx < len(words):
            # Determine how many words in this segment
            segment_words = []
            segment_text_parts = []

            for i in range(self.max_words):
                if word_idx + i >= len(words):
                    break
                segment_words.append(words[word_idx + i])
                segment_text_parts.append(words[word_idx + i])

            if not segment_words:
                break

            # Calculate duration based on character count
            segment_chars = sum(len(w) for w in segment_words)
            segment_duration = (segment_chars / total_chars) * duration if total_chars > 0 else duration / max(1, len(words))

            # Clamp duration
            segment_duration = max(self.min_duration, min(self.max_duration, segment_duration))

            # Make sure we don't exceed end time
            if current_time + segment_duration > end_time:
                segment_duration = end_time - current_time

            # Create styled words
            styled_words = []
            word_duration = segment_duration / len(segment_words)
            word_time = current_time

            for i, word in enumerate(segment_words):
                # Find matching analyzed word
                analyzed = None
                for aw in analyzed_words:
                    if aw.text == word:
                        analyzed = aw
                        break

                if analyzed is None:
                    analyzed = self.nlp.analyze_word(word)

                style = self.style_word(word, analyzed)

                styled_word = StyledWord(
                    text=word,
                    start_time=word_time,
                    end_time=word_time + word_duration,
                    **style
                )
                styled_words.append(styled_word)
                word_time += word_duration

            # Create segment
            segment = StyledSegment(
                index=index,
                start_time=current_time,
                end_time=current_time + segment_duration,
                words=styled_words,
                raw_text=" ".join(segment_text_parts)
            )
            segments.append(segment)

            current_time += segment_duration
            word_idx += len(segment_words)
            index += 1

        return segments

    def generate_styled_srt(self, segments: List[StyledSegment]) -> str:
        """
        Generate SRT with inline styling metadata.

        Format:
        1
        00:00:00,000 --> 00:00:00,600
        [COLOR:#FFFF00][SIZE:large][ANIM:bounce]
        PALAVRA

        Args:
            segments: List of StyledSegment objects

        Returns:
            SRT formatted string with metadata
        """
        lines = []

        for seg in segments:
            # Combine all words in segment
            text_parts = []
            metadata_parts = []

            for word in seg.words:
                text_parts.append(word.text)

                # Only add metadata for emphasized words
                if word.emphasis:
                    metadata_parts.append(
                        f"[COLOR:{word.color}][SIZE:{word.size}][ANIM:{word.animation}]"
                    )

            text = " ".join(text_parts)

            # Format timestamps
            start = self._format_timestamp(seg.start_time)
            end = self._format_timestamp(seg.end_time)

            # Build segment
            lines.append(str(seg.index))
            lines.append(f"{start} --> {end}")

            # Add metadata line if any
            if metadata_parts:
                lines.append(metadata_parts[0])  # Use first word's metadata

            lines.append(text)
            lines.append("")  # Blank line

        return "\n".join(lines)

    def generate_standard_srt(self, segments: List[StyledSegment]) -> str:
        """
        Generate standard SRT without metadata.

        Args:
            segments: List of StyledSegment objects

        Returns:
            Standard SRT formatted string
        """
        lines = []

        for seg in segments:
            start = self._format_timestamp(seg.start_time)
            end = self._format_timestamp(seg.end_time)

            lines.append(str(seg.index))
            lines.append(f"{start} --> {end}")
            lines.append(seg.raw_text)
            lines.append("")

        return "\n".join(lines)

    def generate_keywords_list(self, segments: List[StyledSegment]) -> str:
        """
        Generate a list of keywords for review.

        Args:
            segments: List of StyledSegment objects

        Returns:
            Text list of keywords
        """
        keywords = []

        for seg in segments:
            for word in seg.words:
                if word.emphasis:
                    time_str = self._format_timestamp(word.start_time)
                    keywords.append(f"[{time_str}] {word.text} ({word.animation}, {word.color})")

        if not keywords:
            return "No emphasis keywords detected."

        header = f"Keywords found: {len(keywords)}\n" + "=" * 40 + "\n"
        return header + "\n".join(keywords)

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to SRT timestamp"""
        return format_timestamp(seconds)


# Quick test
if __name__ == "__main__":
    generator = StyleGenerator(preset=StylePreset.TIKTOK_VIRAL)

    test_text = "Isso é absolutamente incrível para vocês"

    segments = generator.process_segment(test_text, 0.0, 3.0)

    print("Standard SRT:")
    print(generator.generate_standard_srt(segments))
    print("\nStyled SRT:")
    print(generator.generate_styled_srt(segments))
    print("\nKeywords:")
    print(generator.generate_keywords_list(segments))
