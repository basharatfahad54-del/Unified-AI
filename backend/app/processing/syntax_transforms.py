import random
import re

from app.processing.text_utils import split_sentences


DISCOURSE_MARKERS = {
    "academic": ["Additionally", "However", "In contrast", "For example", "As a result", "At the same time"],
    "professional": ["Also", "That said", "For example", "Because of this", "In practice", "On the other hand"],
    "casual": ["Also", "But", "So", "For example", "Anyway", "Plus"],
    "conversational": ["Also", "But", "So", "For instance", "Still", "Plus"],
    "technical": ["Also", "However", "For example", "As a result", "In this case", "Note that"],
    "neutral": ["Also", "However", "For example", "As a result", "Still", "In addition"],
}

# Some safe contraction/expansion maps
CONTRACTIONS = [
    (r"\bdo not\b", "don't"),
    (r"\bdoes not\b", "doesn't"),
    (r"\bdid not\b", "didn't"),
    (r"\bis not\b", "isn't"),
    (r"\bare not\b", "aren't"),
    (r"\bwas not\b", "wasn't"),
    (r"\bwere not\b", "weren't"),
    (r"\bcan not\b", "can't"),
    (r"\bcannot\b", "can't"),
    (r"\bwill not\b", "won't"),
    (r"\bshould not\b", "shouldn't"),
    (r"\bwould not\b", "wouldn't"),
    (r"\bcould not\b", "couldn't"),
    (r"\bit is\b", "it's"),
    (r"\bthat is\b", "that's"),
    (r"\bthere is\b", "there's"),
    (r"\bwe are\b", "we're"),
    (r"\bthey are\b", "they're"),
    (r"\byou are\b", "you're"),
    (r"\bI am\b", "I'm"),
]

EXPANSIONS = [(re.escape(v), k.replace(r"\b", "")) for k, v in [
    (r"\bdon't\b", "do not"),
    (r"\bdoesn't\b", "does not"),
    (r"\bdidn't\b", "did not"),
    (r"\bisn't\b", "is not"),
    (r"\baren't\b", "are not"),
    (r"\bwasn't\b", "was not"),
    (r"\bweren't\b", "were not"),
    (r"\bcan't\b", "cannot"),
    (r"\bwon't\b", "will not"),
    (r"\bshouldn't\b", "should not"),
    (r"\bwouldn't\b", "would not"),
    (r"\bcouldn't\b", "could not"),
    (r"\bit's\b", "it is"),
    (r"\bthat's\b", "that is"),
    (r"\bthere's\b", "there is"),
    (r"\bwe're\b", "we are"),
    (r"\bthey're\b", "they are"),
    (r"\byou're\b", "you are"),
    (r"\bI'm\b", "I am"),
]]


def apply_contraction_style(text: str, style: str, intensity: int, rng: random.Random) -> tuple[str, int]:
    """Contract for casual/conversational, expand for academic/formal/technical depending on intensity."""
    prob = 0.2 + (intensity / 100.0) * 0.5
    count = 0
    out = text

    if style in {"casual", "conversational"}:
        for pattern, replacement in CONTRACTIONS:
            regex = re.compile(pattern)
            def repl(m: re.Match[str]) -> str:
                nonlocal count
                if rng.random() > prob:
                    return m.group(0)
                count += 1
                # preserve capitalization
                s = replacement
                if m.group(0)[0].isupper():
                    s = s[0].upper() + s[1:]
                return s
            out = regex.sub(repl, out)
    elif style in {"academic", "technical", "professional"}:
        # expand contractions
        for pattern, replacement in EXPANSIONS:
            regex = re.compile(pattern, flags=re.IGNORECASE)
            def repl(m: re.Match[str]) -> str:
                nonlocal count
                if rng.random() > prob:
                    return m.group(0)
                count += 1
                s = replacement
                if m.group(0)[0].isupper():
                    s = s[0].upper() + s[1:]
                return s
            out = regex.sub(repl, out)
    return out, count


def rotate_discourse_markers(text: str, style: str, intensity: int, rng: random.Random) -> tuple[str, int]:
    markers = DISCOURSE_MARKERS.get(style, DISCOURSE_MARKERS["neutral"])
    # Replace repeated "Additionally/Furthermore/Moreover" at sentence starts
    pattern = re.compile(r"(?m)(^|(?<=[.!?]\s))(?P<marker>Additionally|Furthermore|Moreover|In addition|On top of that),?\s+")
    count = 0
    prob = 0.25 + (intensity / 100.0) * 0.6

    def repl(m: re.Match[str]) -> str:
        nonlocal count
        if rng.random() > prob:
            return m.group(0)
        count += 1
        choice = rng.choice(markers)
        # avoid picking same as original
        original = m.group("marker")
        tries = 0
        while choice.lower() == original.lower() and tries < 4:
            choice = rng.choice(markers)
            tries += 1
        return f"{m.group(1)}{choice}, "

    return pattern.sub(repl, text), count


def vary_sentence_lengths(text: str, intensity: int, rng: random.Random) -> tuple[str, int]:
    """
    Lightly vary rhythm by splitting some long sentences and merging some very short adjacent ones.
    Conservative to preserve meaning.
    """
    sentences = split_sentences(text)
    if len(sentences) < 2:
        return text, 0

    prob_split = 0.15 + (intensity / 100.0) * 0.25
    prob_merge = 0.10 + (intensity / 100.0) * 0.20
    count = 0
    i = 0
    out: list[str] = []
    while i < len(sentences):
        s = sentences[i].strip()
        words = s.split()
        # Merge two short sentences
        if i + 1 < len(sentences):
            nxt = sentences[i + 1].strip()
            if len(words) <= 8 and len(nxt.split()) <= 12 and rng.random() < prob_merge:
                # avoid merging questions/exclamations awkwardly
                if s.endswith(".") and nxt.endswith("."):
                    merged = s[:-1] + ", and " + nxt[0].lower() + nxt[1:]
                    out.append(merged)
                    count += 1
                    i += 2
                    continue
        # Split long sentence at a safe comma/conjunction
        if len(words) > 28 and rng.random() < prob_split:
            m = re.search(r",\s+(and|but|which|while|although|because)\s+", s)
            if m and m.start() > 40 and (len(s) - m.end()) > 25:
                first = s[:m.start()].rstrip() + "."
                conj = m.group(1)
                rest = s[m.end():].strip()
                # Capitalize rest; drop conjunction when it reads better
                if conj.lower() in {"and", "but"}:
                    second = rest[0].upper() + rest[1:] if rest else rest
                else:
                    second = (conj[0].upper() + conj[1:] + " " + rest).strip()
                if second and not second.endswith(('.', '!', '?')):
                    second += "."
                out.append(first)
                out.append(second)
                count += 1
                i += 1
                continue
        out.append(s)
        i += 1

    return " ".join(out), count


def reduce_repeated_sentence_starts(text: str, intensity: int, rng: random.Random) -> tuple[str, int]:
    """Softly vary repeated sentence openings (e.g., 'This ... This ... This ...')."""
    sentences = split_sentences(text)
    if len(sentences) < 3:
        return text, 0
    prob = 0.2 + (intensity / 100.0) * 0.4
    count = 0
    starters = []
    for s in sentences:
        m = re.match(r"^([A-Z][\w']+)", s)
        starters.append(m.group(1).lower() if m else "")

    for i in range(2, len(sentences)):
        if starters[i] and starters[i] == starters[i - 1] == starters[i - 2] and rng.random() < prob:
            s = sentences[i]
            # Simple fallback: prefix with "Also," or "In addition," only for non-conflicting starts
            if not re.match(r"^(Also|But|And|So|However|In addition)\b", s):
                prefix = rng.choice(["Also,", "In addition,", "At the same time,"])
                sentences[i] = prefix + " " + s[0].lower() + s[1:]
                starters[i] = prefix.lower().split()[0]
                count += 1
    return " ".join(sentences), count
