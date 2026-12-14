from __future__ import annotations

import re
import statistics
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from app.processing.analyzer import AI_TELL_PATTERNS, analyze_text
from app.processing.text_utils import (
    split_paragraphs_with_offsets,
    split_sentences_with_offsets,
    word_count,
)

# Human-readable names for the heuristic signal families in analyzer.py.
SIGNAL_LABELS: dict[str, str] = {
    "chatbot_residue": "chatbot residue (assistant-style greetings/sign-offs)",
    "significance_inflation": "inflated significance language",
    "ai_vocabulary": "generic AI-favoured vocabulary",
    "staged_openers": "staged opener phrasing",
    "not_x_but_y": "contrastive 'not X but Y' construction",
    "rule_of_three": "rule-of-three listing",
    "vague_attribution": "vague attribution ('experts say', etc.)",
    "filler_transitions": "filler transition phrase",
    "passive_voice_hint": "passive-voice construction",
    "emdash_overuse": "em dash usage",
}

LABEL_EXPLANATIONS: dict[str, str] = {
    "strong_ai": (
        "This sentence contains a dense cluster of tracked AI-tell patterns and "
        "received a high heuristic score."
    ),
    "mixed": (
        "This sentence mixes some tracked AI-tell patterns with more varied phrasing; "
        "the evidence is inconclusive."
    ),
    "weak_ai": (
        "This sentence contains isolated AI-tell patterns, but the overall pattern "
        "density is low."
    ),
    "human_like": (
        "No tracked AI-tell patterns were prevalent enough to raise the heuristic "
        "score for this sentence."
    ),
}

PARAGRAPH_LABEL_EXPLANATIONS: dict[str, str] = {
    "strong_ai": (
        "This paragraph shows a dense concentration of the tracked AI-writing "
        "patterns and scored high on the heuristic model."
    ),
    "mixed": (
        "This paragraph combines several AI-tell patterns with more varied prose, "
        "so the heuristic signals disagree."
    ),
    "weak_ai": (
        "This paragraph contains a few isolated AI-tell patterns, but their overall "
        "density remains low."
    ),
    "human_like": (
        "This paragraph shows little or none of the tracked AI-writing patterns."
    ),
}

TRANSITION_WORDS = [
    "however",
    "moreover",
    "furthermore",
    "additionally",
    "therefore",
    "thus",
    "consequently",
    "meanwhile",
    "nevertheless",
    "in conclusion",
    "in addition",
    "on the other hand",
    "as a result",
    "for example",
    "for instance",
    "in summary",
    "overall",
    "ultimately",
]

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "so", "of", "to",
    "in", "on", "at", "for", "from", "with", "by", "as", "is", "are", "was", "were",
    "be", "been", "being", "it", "its", "this", "that", "these", "those", "we",
    "you", "they", "he", "she", "i", "not", "no", "do", "does", "did", "can",
    "could", "should", "would", "will", "may", "might", "have", "has", "had",
}


def _score_sentence(sentence: str) -> tuple[float, list[str]]:
    signals = []
    hits = 0
    words = max(len(sentence.split()), 1)
    for name, pattern in AI_TELL_PATTERNS:
        if re.search(pattern, sentence):
            signals.append(name)
            hits += 1
    # simple density heuristic
    score = min(100.0, (hits / max(1, min(words, 30))) * 120 + hits * 8)
    # short sentences are noisy; dampen
    if words < 6:
        score *= 0.6
    return round(score, 2), signals


def _label(score: float) -> str:
    if score >= 65:
        return "strong_ai"
    if score >= 35:
        return "mixed"
    if score >= 15:
        return "weak_ai"
    return "human_like"


def _overall_classification(score: float) -> str:
    if score >= 70:
        return "strong_ai_signals"
    if score >= 40:
        return "mixed_signals"
    if score >= 15:
        return "weak_ai_signals"
    return "mostly_human_like"


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _sentence_explanation(signals: list[str]) -> str:
    if not signals:
        return "No tracked AI-tell pattern matched in this sentence."
    friendly = ", ".join(SIGNAL_LABELS.get(s, s.replace("_", " ")) for s in signals)
    return f"Matched heuristic pattern(s): {friendly}."


def _paragraph_explanation(label: str, signals: list[str]) -> str:
    base = PARAGRAPH_LABEL_EXPLANATIONS.get(label, LABEL_EXPLANATIONS.get(label, ""))
    if signals:
        friendly = ", ".join(SIGNAL_LABELS.get(s, s.replace("_", " ")) for s in signals)
        return f"{base} Signals present: {friendly}."
    return base


def _score_paragraph(sentences: list[dict], paragraph_index: int) -> dict[str, Any]:
    members = [s for s in sentences if s["paragraph_index"] == paragraph_index]
    if not members:
        return {
            "ai_likelihood": 0.0,
            "label": "human_like",
            "signals": [],
        }
    weights = [max(word_count(s["text"]), 1) for s in members]
    weighted = sum(s["ai_likelihood"] * w for s, w in zip(members, weights)) / sum(weights)
    score = round(min(100.0, max(0.0, weighted)), 2)
    signals = _unique([sig for s in members for sig in s["signals"]])
    return {"ai_likelihood": score, "label": _label(score), "signals": signals}


def _repeated_phrase_counts(tokens: list[str], size: int, limit: int) -> list[dict[str, Any]]:
    if len(tokens) < size:
        return []
    counts: Counter[tuple[str, ...]] = Counter(
        tuple(tokens[i : i + size]) for i in range(len(tokens) - size + 1)
    )
    results = []
    for gram, count in counts.items():
        if count < 2:
            continue
        # Ignore phrases made entirely of stopwords; they are rarely meaningful signals.
        if all(token in STOPWORDS for token in gram):
            continue
        results.append({"phrase": " ".join(gram), "count": count})
    results.sort(key=lambda item: (-item["count"], item["phrase"]))
    return results[:limit]


def _technical_analysis(
    text: str, sentences: list[dict], paragraphs: list[dict]
) -> dict[str, Any]:
    """Compute only metrics that can be derived deterministically from the text."""
    lengths = [word_count(s["text"]) for s in sentences]
    word_total = word_count(text)
    normalized_words = re.findall(r"[a-z0-9']+", text.lower())
    unique_words = len(set(normalized_words))

    mean_length = round(statistics.fmean(lengths), 2) if lengths else 0.0
    stdev_length = round(statistics.pstdev(lengths), 2) if len(lengths) > 1 else 0.0
    cv = round(stdev_length / mean_length, 3) if mean_length else 0.0

    vocabulary_diversity = (
        round(unique_words / max(len(normalized_words), 1) * 100, 2)
        if len(normalized_words) >= 20
        else None
    )

    transition_counts = []
    for transition in TRANSITION_WORDS:
        pattern = re.compile(rf"\b{re.escape(transition)}\b", re.IGNORECASE)
        count = len(pattern.findall(text))
        if count:
            transition_counts.append({"transition": transition, "count": count})
    transition_counts.sort(key=lambda item: (-item["count"], item["transition"]))

    opener_counts: Counter[str] = Counter()
    for sentence in sentences:
        match = re.search(r"[A-Za-z][A-Za-z'-]*", sentence["text"])
        if match:
            opener_counts[match.group(0).lower()] += 1
    repeated_openers = [
        {"word": word, "count": count}
        for word, count in opener_counts.most_common()
        if count >= 2
    ][:6]

    mean_paragraph_length = (
        round(word_total / len(paragraphs), 2) if paragraphs else 0.0
    )

    return {
        "total_word_count": word_total,
        "unique_word_count": unique_words,
        "vocabulary_diversity_percent": vocabulary_diversity,
        "mean_sentence_length_words": mean_length,
        "sentence_length_stdev_words": stdev_length,
        "sentence_length_cv": cv,
        "min_sentence_length_words": min(lengths) if lengths else 0,
        "max_sentence_length_words": max(lengths) if lengths else 0,
        "mean_paragraph_length_words": mean_paragraph_length,
        "repeated_phrases": _repeated_phrase_counts(normalized_words, 2, 6)
        + _repeated_phrase_counts(normalized_words, 3, 6),
        "repeated_transitions": transition_counts[:8],
        "repeated_sentence_openers": repeated_openers,
        "em_dash_count": text.count("\u2014"),
        "double_hyphen_count": text.count("--"),
        "exclamation_count": text.count("!"),
        "question_count": text.count("?"),
        "comma_count": text.count(","),
    }


def detect_ai_text(text: str, include_sentences: bool = True) -> dict[str, Any]:
    base = analyze_text(text)
    ai = float(base["ai_tell_score"])
    human = round(max(0.0, 100.0 - ai), 2)

    paragraphs = split_paragraphs_with_offsets(text)
    raw_sentences = split_sentences_with_offsets(text)

    sentence_analysis: list[dict[str, Any]] = []
    highlighted: list[str] = []
    distribution = {"strong_ai": 0, "mixed": 0, "weak_ai": 0, "human_like": 0}

    if include_sentences:
        for sentence in raw_sentences:
            score, signals = _score_sentence(sentence["text"])
            label = _label(score)
            distribution[label] += 1
            sentence_analysis.append(
                {
                    "index": sentence["index"],
                    "text": sentence["text"],
                    "ai_likelihood": score,
                    "label": label,
                    "signals": signals,
                    "start": sentence["start"],
                    "end": sentence["end"],
                    "paragraph_index": sentence["paragraph_index"],
                    "word_count": word_count(sentence["text"]),
                    "explanation": _sentence_explanation(signals),
                }
            )
            if label in {"strong_ai", "mixed"} and len(highlighted) < 10:
                highlighted.append(sentence["text"])

    total_sentences = len(sentence_analysis) or base["sentence_count"]
    percentages = {
        key: round((count / total_sentences) * 100, 2) if total_sentences else 0.0
        for key, count in distribution.items()
    }

    paragraph_analysis: list[dict[str, Any]] = []
    for paragraph in paragraphs:
        scored = _score_paragraph(sentence_analysis, paragraph["index"])
        members = [
            s for s in sentence_analysis if s["paragraph_index"] == paragraph["index"]
        ]
        paragraph_analysis.append(
            {
                "index": paragraph["index"],
                "text": paragraph["text"],
                "start": paragraph["start"],
                "end": paragraph["end"],
                "ai_likelihood": scored["ai_likelihood"],
                "label": scored["label"],
                "signals": scored["signals"],
                "sentence_count": len(members),
                "word_count": word_count(paragraph["text"]),
                "explanation": _paragraph_explanation(scored["label"], scored["signals"]),
            }
        )

    classification = _overall_classification(ai)
    if classification == "strong_ai_signals":
        summary = "The text shows strong heuristic signals commonly associated with AI-generated writing."
    elif classification == "mixed_signals":
        summary = "The text shows mixed signals; some parts resemble AI-writing patterns while others look more natural."
    elif classification == "weak_ai_signals":
        summary = "The text shows weak AI-writing signals. Some patterns were detected, but evidence is limited."
    else:
        summary = "The text shows few heuristic AI-writing signals and appears mostly human-like by this analyzer."

    return {
        "success": True,
        "source_text": text,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "ai_likelihood": ai,
        "human_likelihood": human,
        "mixed_likelihood": percentages["mixed"],
        "classification": classification,
        "confidence_note": "Heuristic estimate based on pattern analysis; not a definitive authorship determination.",
        "word_count": base["word_count"],
        "char_count": base["char_count"],
        "sentence_count": total_sentences,
        "paragraph_count": len(paragraphs),
        "signals": base["signals"],
        "suggestions": base["suggestions"],
        "sentence_analysis": sentence_analysis,
        "paragraph_analysis": paragraph_analysis,
        "sentence_label_distribution": distribution,
        "sentence_label_percentages": percentages,
        "technical_analysis": _technical_analysis(text, sentence_analysis, paragraphs),
        "highlighted_segments": highlighted,
        "limitations": [
            "This detector is heuristic and pattern-based; it does not prove AI or human authorship.",
            "False positives are possible for formal, repetitive, or template-like human writing.",
            "False negatives are possible for edited or carefully prompted AI text.",
            "Sentence-level scores are independent heuristic estimates and are not additive with the overall score.",
            "For higher confidence, combine with human review and domain-specific evaluation.",
        ],
        "summary": summary,
    }
