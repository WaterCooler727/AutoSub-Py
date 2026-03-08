#!/usr/bin/env python3
"""
NLP Processor - Keyword Detection and Analysis for AutoSub Pro
===============================================================
Uses spaCy for Portuguese NLP to detect emphasis words, sentiment,
and optimize retention editing.
"""

import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

# Try to import NLP libraries
NLP_AVAILABLE = False
NLTK_AVAILABLE = False

try:
    import spacy
    NLP_AVAILABLE = True
except Exception:
    # spaCy pode falhar com Python 3.14+ devido a incompatibilidade com pydantic v1
    pass

try:
    import nltk
    from nltk.tokenize import word_tokenize
    from nltk.corpus import stopwords
    NLTK_AVAILABLE = True
except Exception:
    pass


class EmphasisLevel(Enum):
    """Levels of emphasis for words"""
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    EXTREME = 4


class EmphasisType(Enum):
    """Types of emphasis"""
    NORMAL = "normal"
    EMPHASIS = "emphasis"      # Important words
    STRONG = "strong"          # Very important / action words
    HIGHLIGHT = "highlight"    # Key concepts
    EMOTION = "emotion"        # Emotional words
    NUMBER = "number"          # Numbers and quantities
    NAME = "name"              # Proper nouns


@dataclass
class AnalyzedWord:
    """A word with NLP analysis"""
    text: str
    lemma: str
    pos: str                    # Part of speech
    is_stop: bool
    emphasis_level: EmphasisLevel
    emphasis_type: EmphasisType
    confidence: float
    animation_suggestion: str
    color_suggestion: str
    size_suggestion: str


# Portuguese emphasis indicators
PT_EMPHASIS_WORDS = {
    # Intensifiers (HIGH emphasis)
    'muito', 'demais', 'extremamente', 'incrivelmente', 'absurdamente',
    'totalmente', 'completamente', 'absolutamente', 'super', 'mega',
    'hiper', 'ultra', 'máximo', 'mínimo', 'enorme', 'gigante',

    # Action words (STRONG)
    'agora', 'já', 'pare', 'olha', 'veja', 'escuta', 'presta',
    'atenção', 'cuidado', 'importante', 'urgente', 'rápido',

    # Emotional words (EMOTION)
    'amor', 'ódio', 'raiva', 'medo', 'feliz', 'triste', 'incrível',
    'horrível', 'maravilhoso', 'terrível', 'lindo', 'feio',
    'impressionante', 'chocante', 'surpreendente',

    # Negative emphasis
    'nunca', 'jamais', 'nada', 'ninguém', 'impossível', 'proibido',

    # Positive emphasis
    'sempre', 'tudo', 'todos', 'possível', 'fácil', 'simples',
    'melhor', 'pior', 'primeiro', 'último', 'único',
}

PT_EMOTION_WORDS = {
    'amor', 'ódio', 'raiva', 'medo', 'alegria', 'tristeza',
    'felicidade', 'ansiedade', 'frustração', 'esperança',
    'desespero', 'paixão', 'saudade', 'vergonha', 'orgulho',
}

PT_ACTION_VERBS = {
    'fazer', 'criar', 'destruir', 'matar', 'salvar', 'ajudar',
    'correr', 'lutar', 'ganhar', 'perder', 'comprar', 'vender',
    'descobrir', 'revelar', 'mostrar', 'esconder', 'começar',
    'terminar', 'parar', 'continuar',
}

# POS tags that typically get emphasis
EMPHASIS_POS_TAGS = {
    'NOUN': EmphasisLevel.MEDIUM,      # Nouns
    'VERB': EmphasisLevel.MEDIUM,      # Verbs
    'ADJ': EmphasisLevel.MEDIUM,       # Adjectives
    'ADV': EmphasisLevel.LOW,          # Adverbs
    'PROPN': EmphasisLevel.HIGH,       # Proper nouns (names)
    'NUM': EmphasisLevel.MEDIUM,       # Numbers
    'INTJ': EmphasisLevel.HIGH,        # Interjections
}

# Animation suggestions based on word type
ANIMATION_MAP = {
    EmphasisType.NORMAL: "none",
    EmphasisType.EMPHASIS: "pop",
    EmphasisType.STRONG: "bounce",
    EmphasisType.HIGHLIGHT: "glow",
    EmphasisType.EMOTION: "shake",
    EmphasisType.NUMBER: "zoom",
    EmphasisType.NAME: "slide",
}

# Color suggestions
COLOR_MAP = {
    EmphasisType.NORMAL: "#FFFFFF",      # White
    EmphasisType.EMPHASIS: "#FFFF00",    # Yellow
    EmphasisType.STRONG: "#FF6600",      # Orange
    EmphasisType.HIGHLIGHT: "#00FF00",   # Green
    EmphasisType.EMOTION: "#FF0000",     # Red
    EmphasisType.NUMBER: "#00FFFF",      # Cyan
    EmphasisType.NAME: "#FF00FF",        # Magenta
}

# Size suggestions
SIZE_MAP = {
    EmphasisLevel.NONE: "normal",
    EmphasisLevel.LOW: "normal",
    EmphasisLevel.MEDIUM: "large",
    EmphasisLevel.HIGH: "extra-large",
    EmphasisLevel.EXTREME: "extra-large",
}


class NLPProcessor:
    """
    NLP processor for analyzing text and detecting keywords/emphasis.
    Supports Portuguese with spaCy or NLTK fallback.
    """

    # Maps EmphasisType enum names to keyword_categories keys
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
        language: str = "pt",
        sensitivity: str = "medium",
        use_spacy: bool = True,
        keyword_categories: dict = None
    ):
        """
        Initialize NLP processor.

        Args:
            language: Language code ('pt' for Portuguese)
            sensitivity: Emphasis sensitivity ('low', 'medium', 'high')
            use_spacy: Whether to use spaCy (True) or NLTK fallback (False)
            keyword_categories: Per-category config (enabled, color, size)
        """
        self.language = language
        self.sensitivity = sensitivity
        self.nlp = None
        self.stopwords = set()
        self.keyword_categories = keyword_categories or {}

        # Build overridden COLOR_MAP and disabled set
        self._color_overrides = {}
        self._size_overrides = {}
        self._disabled_types = set()
        for etype, cat_key in self._TYPE_TO_CATEGORY.items():
            cat = self.keyword_categories.get(cat_key, {})
            if cat.get('enabled', True) is False:
                self._disabled_types.add(etype)
            if 'color' in cat:
                self._color_overrides[etype] = cat['color']
            if 'size' in cat:
                self._size_overrides[etype] = cat['size']

        # Sensitivity thresholds
        self.sensitivity_thresholds = {
            'low': 0.7,      # Only very obvious keywords
            'medium': 0.5,   # Balanced
            'high': 0.3,     # More keywords detected
        }
        self.threshold = self.sensitivity_thresholds.get(sensitivity, 0.5)

        # Try to load NLP model
        self._load_model(use_spacy)

    def _load_model(self, use_spacy: bool):
        """Load spaCy or NLTK model"""

        if use_spacy and NLP_AVAILABLE:
            try:
                # Try Portuguese models in order of preference
                models = ['pt_core_news_lg', 'pt_core_news_md', 'pt_core_news_sm']
                for model_name in models:
                    try:
                        self.nlp = spacy.load(model_name)
                        print(f"   NLP: spaCy model '{model_name}' loaded")
                        return
                    except OSError:
                        continue

                # If no Portuguese model, try multilingual
                try:
                    self.nlp = spacy.load('xx_ent_wiki_sm')
                    print("   NLP: spaCy multilingual model loaded")
                    return
                except OSError:
                    pass

            except Exception as e:
                print(f"   NLP: spaCy error: {e}")

        # Fallback to NLTK
        if NLTK_AVAILABLE:
            try:
                nltk.download('punkt', quiet=True)
                nltk.download('stopwords', quiet=True)
                nltk.download('averaged_perceptron_tagger', quiet=True)
                self.stopwords = set(stopwords.words('portuguese'))
                print("   NLP: NLTK fallback loaded")
                return
            except Exception as e:
                print(f"   NLP: NLTK error: {e}")

        # No NLP available - use basic rules
        print("   NLP: Using basic rule-based analysis (install spaCy for better results)")
        self._load_basic_stopwords()

    def _load_basic_stopwords(self):
        """Load basic Portuguese stopwords without NLTK"""
        self.stopwords = {
            'o', 'a', 'os', 'as', 'um', 'uma', 'uns', 'umas',
            'de', 'da', 'do', 'das', 'dos', 'em', 'na', 'no', 'nas', 'nos',
            'por', 'para', 'com', 'sem', 'sob', 'sobre',
            'e', 'ou', 'mas', 'porém', 'contudo', 'todavia',
            'que', 'se', 'como', 'quando', 'onde', 'porque',
            'eu', 'tu', 'ele', 'ela', 'nós', 'vós', 'eles', 'elas',
            'me', 'te', 'se', 'nos', 'vos', 'lhe', 'lhes',
            'meu', 'minha', 'teu', 'tua', 'seu', 'sua',
            'este', 'esta', 'esse', 'essa', 'aquele', 'aquela',
            'isto', 'isso', 'aquilo',
            'ser', 'estar', 'ter', 'haver', 'ir', 'vir',
            'é', 'são', 'foi', 'foram', 'era', 'eram',
            'está', 'estão', 'estava', 'estavam',
            'tem', 'têm', 'tinha', 'tinham',
            'vai', 'vão', 'ia', 'iam',
            'não', 'sim', 'já', 'ainda', 'também', 'só', 'mais', 'menos',
            'muito', 'pouco', 'bem', 'mal',
        }

    def analyze_word(self, word: str, pos: str = None, context: List[str] = None) -> AnalyzedWord:
        """
        Analyze a single word for emphasis.

        Args:
            word: The word to analyze
            pos: Part-of-speech tag (optional)
            context: Surrounding words for context (optional)

        Returns:
            AnalyzedWord with analysis results
        """
        word_lower = word.lower().strip()
        lemma = word_lower
        is_stop = word_lower in self.stopwords

        # Default values
        emphasis_level = EmphasisLevel.NONE
        emphasis_type = EmphasisType.NORMAL
        confidence = 0.5

        # Skip very short words
        if len(word_lower) < 2:
            return AnalyzedWord(
                text=word,
                lemma=lemma,
                pos=pos or "UNKNOWN",
                is_stop=True,
                emphasis_level=EmphasisLevel.NONE,
                emphasis_type=EmphasisType.NORMAL,
                confidence=1.0,
                animation_suggestion="none",
                color_suggestion="#FFFFFF",
                size_suggestion="normal"
            )

        # Check if it's a number
        if word_lower.isdigit() or re.match(r'^\d+[.,]?\d*$', word_lower):
            emphasis_level = EmphasisLevel.MEDIUM
            emphasis_type = EmphasisType.NUMBER
            confidence = 0.9

        # Check against emphasis word lists
        elif word_lower in PT_EMPHASIS_WORDS:
            emphasis_level = EmphasisLevel.HIGH
            emphasis_type = EmphasisType.EMPHASIS
            confidence = 0.85

        elif word_lower in PT_EMOTION_WORDS:
            emphasis_level = EmphasisLevel.HIGH
            emphasis_type = EmphasisType.EMOTION
            confidence = 0.85

        elif word_lower in PT_ACTION_VERBS:
            emphasis_level = EmphasisLevel.MEDIUM
            emphasis_type = EmphasisType.STRONG
            confidence = 0.75

        # Check if it's a proper noun (capitalized in middle of sentence)
        elif word[0].isupper() and not is_stop:
            emphasis_level = EmphasisLevel.MEDIUM
            emphasis_type = EmphasisType.NAME
            confidence = 0.7

        # Check by POS tag
        elif pos and pos in EMPHASIS_POS_TAGS:
            if not is_stop:
                emphasis_level = EMPHASIS_POS_TAGS[pos]
                emphasis_type = EmphasisType.EMPHASIS
                confidence = 0.6

        # Long words often carry meaning
        elif len(word_lower) > 8 and not is_stop:
            emphasis_level = EmphasisLevel.LOW
            emphasis_type = EmphasisType.EMPHASIS
            confidence = 0.55

        # Apply sensitivity threshold
        if confidence < self.threshold:
            emphasis_level = EmphasisLevel.NONE
            emphasis_type = EmphasisType.NORMAL

        # Check if this category is disabled by the user
        if emphasis_type in self._disabled_types:
            emphasis_level = EmphasisLevel.NONE
            emphasis_type = EmphasisType.NORMAL

        # Get suggestions based on analysis (with user overrides)
        animation = ANIMATION_MAP.get(emphasis_type, "none")
        color = self._color_overrides.get(emphasis_type, COLOR_MAP.get(emphasis_type, "#FFFFFF"))
        size = self._size_overrides.get(emphasis_type, SIZE_MAP.get(emphasis_level, "normal"))

        return AnalyzedWord(
            text=word,
            lemma=lemma,
            pos=pos or "UNKNOWN",
            is_stop=is_stop,
            emphasis_level=emphasis_level,
            emphasis_type=emphasis_type,
            confidence=confidence,
            animation_suggestion=animation,
            color_suggestion=color,
            size_suggestion=size
        )

    def analyze_text(self, text: str) -> List[AnalyzedWord]:
        """
        Analyze a text segment and return analyzed words.

        Args:
            text: Text to analyze

        Returns:
            List of AnalyzedWord objects
        """
        results = []

        if self.nlp:
            # Use spaCy
            doc = self.nlp(text)
            for token in doc:
                analyzed = self.analyze_word(
                    token.text,
                    pos=token.pos_,
                    context=[t.text for t in doc]
                )
                # Override with spaCy lemma
                analyzed.lemma = token.lemma_
                results.append(analyzed)
        else:
            # Basic tokenization
            words = re.findall(r'\b[\w]+\b', text)
            for word in words:
                results.append(self.analyze_word(word))

        return results

    def get_keywords(self, text: str) -> List[Tuple[str, EmphasisType, float]]:
        """
        Extract keywords from text with their emphasis type and confidence.

        Args:
            text: Text to analyze

        Returns:
            List of (word, emphasis_type, confidence) tuples
        """
        analyzed = self.analyze_text(text)
        keywords = [
            (w.text, w.emphasis_type, w.confidence)
            for w in analyzed
            if w.emphasis_level != EmphasisLevel.NONE
        ]
        return keywords

    def calculate_retention_score(
        self,
        segments: List[Dict],
        ideal_wps: float = 2.5,
        ideal_duration: float = 0.7
    ) -> Dict:
        """
        Calculate retention optimization score for subtitles.

        Args:
            segments: List of subtitle segments with 'text', 'start', 'end'
            ideal_wps: Ideal words per second
            ideal_duration: Ideal segment duration in seconds

        Returns:
            Dictionary with retention metrics and score
        """
        if not segments:
            return {'score': 0, 'issues': ['No segments']}

        total_words = 0
        total_duration = 0
        issues = []
        segment_scores = []

        for i, seg in enumerate(segments):
            text = seg.get('text', '')
            start = seg.get('start', 0)
            end = seg.get('end', 0)
            duration = end - start

            words = text.split()
            word_count = len(words)
            total_words += word_count
            total_duration += duration

            # Calculate segment score
            seg_score = 100

            # Check words per segment (ideal: 1-3)
            if word_count > 3:
                seg_score -= (word_count - 3) * 10
                issues.append(f"Segment {i+1}: Too many words ({word_count})")

            # Check duration (ideal: 0.4-1.0s)
            if duration < 0.3:
                seg_score -= 20
                issues.append(f"Segment {i+1}: Too short ({duration:.2f}s)")
            elif duration > 1.5:
                seg_score -= 15
                issues.append(f"Segment {i+1}: Too long ({duration:.2f}s)")

            # Check for long words
            long_words = [w for w in words if len(w) > 10]
            if long_words:
                seg_score -= len(long_words) * 5

            segment_scores.append(max(0, seg_score))

        # Calculate overall metrics
        avg_wps = total_words / total_duration if total_duration > 0 else 0
        avg_duration = total_duration / len(segments)
        avg_words = total_words / len(segments)

        # Overall score
        overall_score = sum(segment_scores) / len(segment_scores) if segment_scores else 0

        # Adjust for ideal WPS
        wps_diff = abs(avg_wps - ideal_wps)
        overall_score -= wps_diff * 10

        return {
            'score': max(0, min(100, overall_score)),
            'total_words': total_words,
            'total_duration': total_duration,
            'avg_words_per_segment': round(avg_words, 2),
            'avg_segment_duration': round(avg_duration, 2),
            'words_per_second': round(avg_wps, 2),
            'segment_count': len(segments),
            'issues': issues[:10],  # Limit to 10 issues
            'recommendation': self._get_recommendation(avg_wps, avg_duration, avg_words)
        }

    def _get_recommendation(self, wps: float, duration: float, words: float) -> str:
        """Generate recommendation based on metrics"""
        recommendations = []

        if wps > 3.5:
            recommendations.append("Reduce speech pace or increase segment count")
        elif wps < 1.5:
            recommendations.append("Consider more dynamic pacing")

        if duration > 1.2:
            recommendations.append("Split longer segments for better retention")
        elif duration < 0.4:
            recommendations.append("Merge very short segments")

        if words > 3:
            recommendations.append("Use 1-2 words per segment for TikTok style")

        return "; ".join(recommendations) if recommendations else "Good retention optimization!"


# Quick test
if __name__ == "__main__":
    processor = NLPProcessor(language="pt", sensitivity="medium")

    test_text = "Isso é absolutamente incrível! O João descobriu algo muito importante."

    print("\nAnalyzing:", test_text)
    print("-" * 50)

    for word in processor.analyze_text(test_text):
        if word.emphasis_level != EmphasisLevel.NONE:
            print(f"{word.text}: {word.emphasis_type.value} ({word.confidence:.2f})")
            print(f"  Animation: {word.animation_suggestion}, Color: {word.color_suggestion}")
