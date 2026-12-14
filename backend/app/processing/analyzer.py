import re
from dataclasses import dataclass

from app.processing.text_utils import char_count, split_paragraphs, split_sentences, word_count


@dataclass
class Signal:
    pattern: str
    count: int
    examples: list[str]


AI_TELL_PATTERNS: list[tuple[str, str]] = [
    ("chatbot_residue", r"(?i)\b(great question|i hope this helps|let me know if you'd like|as an ai|certainly!|absolutely!)\b"),
    ("significance_inflation", r"(?i)\b(testament|pivotal|crucial|vital role|game changer|groundbreaking|revolutionary|transformative)\b"),
    ("ai_vocabulary", r"(?i)\b(delve|tapestry|landscape|robust|seamless|leverage|utilize|furthermore|moreover|additionally|in conclusion)\b"),
    ("staged_openers", r"(?im)^(here's the thing|here's what you need to know|let's dive in|let's break this down)\b"),
    ("not_x_but_y", r"(?i)\b(not just\b[^.]{0,80}\bbut\b|it's not\b[^.]{0,80}\bit's\b)"),
    ("rule_of_three", r"(?i)\b(\w+),\s+(\w+),\s+and\s+(\w+)\b"),
    ("vague_attribution", r"(?i)\b(experts say|many believe|it is widely known|studies show)\b"),
    ("filler_transitions", r"(?i)\b(on the other hand|it is worth noting|at the end of the day|in today's world)\b"),
    ("passive_voice_hint", r"(?i)\b(was|were|is|are|been|being)\s+\w+ed\b"),
    ("emdash_overuse", r"\u2014|--"),
]


SUGGESTIONS = {
    "chatbot_residue": "Remove chatbot greetings, offers, and sign-offs.",
    "significance_inflation": "Replace inflated claims with concrete facts or outcomes.",
    "ai_vocabulary": "Swap generic AI-favored words for plain, specific language.",
    "staged_openers": "Cut staged run-ups and start with the point.",
    "not_x_but_y": "Use 'not X but Y' only for real contrasts; otherwise state the point directly.",
    "rule_of_three": "Keep triads only when each item carries distinct meaning.",
    "vague_attribution": "Name the source or remove vague authority claims.",
    "filler_transitions": "Use transitions only when they clarify the relationship between ideas.",
    "passive_voice_hint": "Use active voice when it clarifies who did what.",
    "emdash_overuse": "Use commas or periods where the relationship is simple.",
}


def analyze_text(text: str) -> dict:
    signals: list[Signal] = []
    total_hits = 0
    words = max(word_count(text), 1)

    for name, pattern in AI_TELL_PATTERNS:
        regex = re.compile(pattern)
        matches = list(regex.finditer(text))
        if not matches:
            continue
        examples = []
        for m in matches[:3]:
            start = max(0, m.start() - 35)
            end = min(len(text), m.end() + 35)
            snippet = re.sub(r"\s+", " ", text[start:end]).strip()
            examples.append(snippet)
        signals.append(Signal(pattern=name, count=len(matches), examples=examples))
        total_hits += len(matches)

    # Heuristic score: density per 100 words, capped.
    density = (total_hits / words) * 100.0
    # weight certain signals
    weight_bonus = 0
    names = {s.pattern for s in signals}
    if "chatbot_residue" in names:
        weight_bonus += 15
    if "ai_vocabulary" in names:
        weight_bonus += 10
    if "significance_inflation" in names:
        weight_bonus += 10
    score = min(100.0, round(density * 8 + weight_bonus, 2))

    suggestions = []
    for s in sorted(signals, key=lambda x: x.count, reverse=True):
        sug = SUGGESTIONS.get(s.pattern)
        if sug and sug not in suggestions:
            suggestions.append(sug)
    if not suggestions:
        suggestions.append("No strong AI-writing signals detected by heuristics. Still review for voice and clarity.")

    return {
        "char_count": char_count(text),
        "word_count": word_count(text),
        "sentence_count": len(split_sentences(text)),
        "paragraph_count": len(split_paragraphs(text)),
        "ai_tell_score": score,
        "signals": [s.__dict__ for s in signals],
        "suggestions": suggestions,
    }
