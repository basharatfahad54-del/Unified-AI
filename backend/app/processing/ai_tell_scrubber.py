import random
import re
from dataclasses import dataclass


@dataclass
class ScrubResult:
    text: str
    replacements: int
    applied: list[str]


# Common AI-isms / formulaic phrases (inspired by Turnitout demo + Humanizer-main patterns)
PHRASE_REPLACEMENTS: list[tuple[str, list[str]]] = [
    (r"\bIn conclusion,?\s*", ["To wrap up, ", "Overall, ", "In the end, "]),
    (r"\bIt is important to note that\b", ["Worth noting:", "Note that", "Keep in mind that"]),
    (r"\bIt is worth noting that\b", ["Note that", "Worth mentioning:", "One thing to keep in mind:"]),
    (r"\b[Ii]t is important to delve into\b", ["we should look closely at", "it's worth examining", "let's look at"]),
    (r"\b[Dd]elve into\b", ["look at", "examine", "explore", "dig into"]),
    (r"\b[Dd]elve deep into the multifaceted dimensions of\b", ["examine the details of", "look closely at", "explore"]),
    (r"\bcomprehensive tapestry\b", ["broad range", "mix", "wide range"]),
    (r"\bplays a pivotal role in illustrating\b", ["clearly shows", "shows", "makes clear"]),
    (r"\bplays a pivotal role\b", ["matters a lot", "is important", "is key"]),
    (r"\bstands as a testament to\b", ["shows", "reflects", "is proof of"]),
    (r"\bserves as a testament to\b", ["shows", "reflects", "demonstrates"]),
    (r"\b[Ff]urthermore, the interplay between\b", ["Also, balancing", "Also, the relationship between", "Plus, how"]),
    (r"\b[Ff]urthermore,?\s*", ["Also, ", "In addition, ", "Plus, "]),
    (r"\b[Mm]oreover, in today's fast-paced digital era,?\s*", ["Today, ", "Now, ", "These days, "]),
    (r"\b[Mm]oreover,?\s*", ["Also, ", "Besides, ", "On top of that, "]),
    (r"\b[Aa]dditionally,?\s*", ["Also, ", "Another thing: ", "Plus, "]),
    (r"\bprovides a robust framework\b", ["gives a solid basis", "offers a solid base", "provides a strong base"]),
    (r"\brobust framework\b", ["solid base", "strong foundation", "clear structure"]),
    (r"\bserves as a critical milestone\b", ["is a major turning point", "marks an important step", "is a big step"]),
    (r"\bcannot be overlooked\b", ["can't be ignored", "matters", "needs attention"]),
    (r"\b[Uu]ltimately, this paradigm shift\b", ["In the end, this shift", "This shift", "In the long run, this change"]),
    (r"\bparadigm shift\b", ["major change", "shift", "big change"]),
    (r"\ba testament to\b", ["a sign of", "proof of", "evidence of"]),
    (r"\b[Tt]he landscape of\b", ["the world of", "the field of", ""]),
    (r"\bnavigate the complexities of\b", ["deal with", "handle", "work through"]),
    (r"\bunderscores the importance of\b", ["shows why", "highlights why", "shows the value of"]),
    (r"\bleverage\b", ["use", "make use of", "apply"]),
    (r"\butilize\b", ["use", "apply"]),
    (r"\bfacilitate\b", ["help", "make easier", "enable"]),
    (r"\bempower\b", ["help", "let", "enable"]),
    (r"\bgame changer\b", ["big improvement", "major improvement", "real difference"]),
    (r"\bgame-changer\b", ["big improvement", "major improvement", "real difference"]),
    (r"\bcutting-edge\b", ["modern", "latest", "new"]),
    (r"\bstate-of-the-art\b", ["modern", "latest", "advanced"]),
    (r"\bseamless\b", ["smooth", "easy", "simple"]),
    (r"\bmeticulous\b", ["careful", "thorough", "detailed"]),
    (r"\bpivotal\b", ["important", "key", "central"]),
    (r"\bcrucial\b", ["important", "key", "needed"]),
    (r"\bintricate\b", ["complex", "detailed", "complicated"]),
    (r"\bmultifaceted\b", ["complex", "varied", "many-sided"]),
    (r"\bholistic\b", ["complete", "whole", "full"]),
    (r"\bsynergy\b", ["teamwork", "cooperation", "combined effect"]),
]

# Chatbot residue / wrappers (from Humanizer-main pattern 22)
CHATBOT_RESIDUE: list[tuple[str, str]] = [
    (r"(?im)^\s*Great question!?\s*", ""),
    (r"(?im)^\s*That's a great question!?\s*", ""),
    (r"(?im)^\s*You're absolutely right!?\s*", ""),
    (r"(?im)^\s*Absolutely!?\s*", ""),
    (r"(?im)^\s*Certainly!?\s*", ""),
    (r"(?im)^\s*Of course!?\s*", ""),
    (r"(?im)^\s*Sure!?\s*", ""),
    (r"(?i)\bI hope this helps!?\s*", ""),
    (r"(?i)\bLet me know if you(?:'d| would) like.*$", ""),
    (r"(?i)\bFeel free to ask.*$", ""),
    (r"(?i)\bWant me to go deeper\??\s*", ""),
    (r"(?i)\bHere's (?:a|the) (?:summary|breakdown|overview)[:.]?\s*", ""),
]

# Staged run-up phrases (Humanizer-main pattern 4)
STAGED_OPENERS: list[tuple[str, list[str]]] = [
    (r"(?im)^Here's the thing[:.]?\s*", [""]),
    (r"(?im)^Here's what you need to know[:.]?\s*", [""]),
    (r"(?im)^The part nobody tells you about\??\s*", [""]),
    (r"(?im)^Let's dive in!?\s*", [""]),
    (r"(?im)^Let's break this down\.?\s*", [""]),
]


def _apply_replacements(text: str, rules: list[tuple[str, list[str]]], rng: random.Random, intensity: int) -> ScrubResult:
    out = text
    total = 0
    applied: list[str] = []
    # Higher intensity => apply more replacements
    prob = 0.35 + (intensity / 100.0) * 0.6  # 0.41..0.95
    for pattern, options in rules:
        regex = re.compile(pattern)
        matches = list(regex.finditer(out))
        if not matches:
            continue
        def repl(_m: re.Match[str]) -> str:
            nonlocal total
            if rng.random() > prob:
                return _m.group(0)
            choice = rng.choice(options)
            total += 1
            applied.append(pattern)
            # preserve trailing space behavior lightly
            return choice
        out = regex.sub(repl, out)
    return ScrubResult(text=out, replacements=total, applied=applied)


def scrub_ai_tells(text: str, intensity: int = 70, seed: int | None = None) -> ScrubResult:
    rng = random.Random(seed)
    total = 0
    applied: list[str] = []
    out = text

    # Remove chatbot residue (always safe to attempt)
    for pattern, replacement in CHATBOT_RESIDUE:
        new_out, n = re.subn(pattern, replacement, out)
        if n:
            total += n
            applied.append(f"chatbot_residue:{pattern[:30]}")
            out = new_out

    # Staged openers
    staged = _apply_replacements(out, STAGED_OPENERS, rng, max(intensity, 60))
    out = staged.text
    total += staged.replacements
    applied.extend(["staged_opener"] * staged.replacements)

    # Phrase replacements
    phr = _apply_replacements(out, PHRASE_REPLACEMENTS, rng, intensity)
    out = phr.text
    total += phr.replacements
    applied.extend(phr.applied)

    # Clean up spacing artifacts
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r" \n", "\n", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = out.strip()

    return ScrubResult(text=out, replacements=total, applied=applied)
