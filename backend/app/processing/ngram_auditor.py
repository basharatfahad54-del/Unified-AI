import re
from collections import Counter

from app.processing.text_utils import WORD_RE


def find_repeated_ngrams(text: str, n: int = 5, min_repeats: int = 2) -> list[tuple[str, int]]:
    words = [w.lower() for w in WORD_RE.findall(text)]
    if len(words) < n:
        return []
    grams = [" ".join(words[i:i+n]) for i in range(len(words) - n + 1)]
    counts = Counter(grams)
    # filter out very generic grams
    generic = {"in the context of", "at the end of the", "as well as the", "on the other hand"}
    results = [(g, c) for g, c in counts.items() if c >= min_repeats and g not in generic]
    results.sort(key=lambda x: (-x[1], -len(x[0])))
    return results[:20]


def disrupt_repeated_ngrams(text: str, n: int = 5) -> tuple[str, int]:
    """
    Light disruption: for repeated n-grams, replace the second+ occurrence by removing a filler word
    or swapping a common connective inside the phrase. Conservative.
    """
    repeated = find_repeated_ngrams(text, n=n, min_repeats=2)
    if not repeated:
        return text, 0
    out = text
    disruptions = 0
    for gram, _count in repeated:
        # Create a softer variant by removing a middle stopword if present
        words = gram.split()
        variant = None
        for sw in ["the", "a", "an", "of", "to", "that", "very", "really"]:
            if sw in words[1:-1]:
                idx = words[1:-1].index(sw) + 1
                variant_words = words[:idx] + words[idx+1:]
                if len(variant_words) >= 3:
                    variant = " ".join(variant_words)
                    break
        if not variant:
            continue
        # replace only second+ occurrences (case-insensitive)
        pattern = re.compile(r"\b" + re.escape(gram) + r"\b", flags=re.IGNORECASE)
        seen = 0
        def repl(m: re.Match[str]) -> str:
            nonlocal seen, disruptions
            seen += 1
            if seen == 1:
                return m.group(0)
            disruptions += 1
            # try to match capitalization loosely
            repl_text = variant
            if m.group(0)[0].isupper():
                repl_text = repl_text[0].upper() + repl_text[1:]
            return repl_text
        out = pattern.sub(repl, out)
    return out, disruptions
