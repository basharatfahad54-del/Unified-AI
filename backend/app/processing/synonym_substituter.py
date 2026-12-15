import os
import random
import re
from dataclasses import dataclass

from app.processing.text_utils import WORD_RE


# Small built-in fallback synonyms (safe/common). Used when NLTK WordNet isn't available.
BUILTIN_SYNONYMS: dict[str, list[str]] = {
    "use": ["use", "apply", "rely on"],
    "used": ["used", "applied", "relied on"],
    "using": ["using", "applying", "working with"],
    "make": ["make", "create", "build"],
    "makes": ["makes", "creates", "builds"],
    "made": ["made", "created", "built"],
    "important": ["important", "meaningful", "significant"],
    "good": ["good", "solid", "strong"],
    "bad": ["bad", "poor", "weak"],
    "big": ["big", "large", "major"],
    "small": ["small", "minor", "modest"],
    "help": ["help", "support", "assist"],
    "helps": ["helps", "supports", "assists"],
    "show": ["show", "reveal", "indicate"],
    "shows": ["shows", "reveals", "indicates"],
    "need": ["need", "require", "call for"],
    "needs": ["needs", "requires", "calls for"],
    "often": ["often", "frequently", "regularly"],
    "many": ["many", "plenty of", "a lot of"],
    "people": ["people", "individuals", "folks"],
    "get": ["get", "receive", "obtain"],
    "gets": ["gets", "receives", "obtains"],
    "improve": ["improve", "strengthen", "refine"],
    "improves": ["improves", "strengthens", "refines"],
    "improved": ["improved", "strengthened", "refined"],
    "change": ["change", "shift", "adjustment"],
    "changes": ["changes", "shifts", "adjustments"],
    "fast": ["fast", "quick", "rapid"],
    "slow": ["slow", "gradual", "unhurried"],
    "clear": ["clear", "plain", "straightforward"],
    "complex": ["complex", "complicated", "layered"],
    "simple": ["simple", "straightforward", "plain"],
    "hard": ["hard", "difficult", "tough"],
    "easy": ["easy", "simple", "straightforward"],
    "start": ["start", "begin", "kick off"],
    "end": ["end", "finish", "wrap up"],
    "idea": ["idea", "thought", "concept"],
    "result": ["result", "outcome", "effect"],
    "results": ["results", "outcomes", "effects"],
    "problem": ["problem", "issue", "challenge"],
    "problems": ["problems", "issues", "challenges"],
    "method": ["method", "approach", "way"],
    "methods": ["methods", "approaches", "ways"],
}


@dataclass
class SynonymResult:
    text: str
    replacements: int


class SynonymSubstituter:
    def __init__(self) -> None:
        self._wordnet = None
        self._wordnet_ready = False
        self._try_load_wordnet()

    def _try_load_wordnet(self) -> None:
        try:
            import nltk
            from nltk.corpus import wordnet as wn

            # Vercel functions have a read-only source filesystem and unpredictable
            # outbound downloads; use the built-in synonym map there.
            try:
                wn.synsets("test")
            except LookupError:
                if not os.getenv("VERCEL"):
                    try:
                        nltk.download("wordnet", quiet=True)
                        nltk.download("omw-1.4", quiet=True)
                    except Exception:
                        pass
                wn.synsets("test")
            self._wordnet = wn
            self._wordnet_ready = True
        except Exception:
            self._wordnet = None
            self._wordnet_ready = False

    @property
    def using_wordnet(self) -> bool:
        return self._wordnet_ready

    def _candidates_wordnet(self, word: str) -> list[str]:
        wn = self._wordnet
        if wn is None:
            return []
        syns = wn.synsets(word)
        out: list[str] = []
        seen = set()
        for syn in syns[:5]:
            for lemma in syn.lemmas()[:5]:
                name = lemma.name().replace("_", " ")
                if not name or not name.isascii():
                    continue
                if name.lower() == word.lower():
                    continue
                if not re.fullmatch(r"[A-Za-z][A-Za-z '\-]*", name):
                    continue
                key = name.lower()
                if key in seen:
                    continue
                seen.add(key)
                out.append(name)
                if len(out) >= 5:
                    return out
        return out

    def candidates(self, word: str) -> list[str]:
        lw = word.lower()
        out = []
        # Prefer curated builtins first (higher quality / safer).
        if lw in BUILTIN_SYNONYMS:
            out.extend([s for s in BUILTIN_SYNONYMS[lw] if s.lower() != lw])

        # Use WordNet only when we have no curated builtin candidates.
        if self._wordnet_ready and not out:
            blocked = {
                "melioration", "exemplar", "utilization", "commence", "unlined",
                "betterment", "exemplary", "punter", "newsmonger", "educe",
            }
            for c in self._candidates_wordnet(lw):
                if " " in c or "-" in c:
                    continue
                if len(c) < 3 or len(c) > 10:
                    continue
                if c.lower() in blocked:
                    continue
                if c.lower() != lw and c.lower() not in {x.lower() for x in out}:
                    out.append(c)

        # dedupe preserve order
        seen = set()
        uniq = []
        for c in out:
            k = c.lower()
            if k in seen:
                continue
            seen.add(k)
            uniq.append(c)
        return uniq[:5]

    def substitute(self, text: str, intensity: int = 70, seed: int | None = None, protected: set[str] | None = None) -> SynonymResult:
        rng = random.Random(seed)
        protected = {p.lower() for p in (protected or set())}
        # Never substitute common discourse/structural words; these break meaning/flow.
        protected.update({
            "example", "however", "therefore", "moreover", "furthermore", "additionally",
            "also", "but", "and", "or", "because", "although", "while", "when", "where",
            "then", "than", "not", "very", "just", "into", "over", "under", "between",
            "this", "that", "these", "those", "is", "are", "was", "were", "be", "been",
        })
        # Probability per eligible word. Keep conservative to preserve readability.
        prob = 0.02 + (intensity / 100.0) * 0.08  # 0.028..0.10
        replacements = 0

        def repl(m: re.Match[str]) -> str:
            nonlocal replacements
            word = m.group(0)
            lw = word.lower()
            if lw in protected or len(lw) < 4:
                return word
            # Skip capitalized proper-noun-like words in middle of sentences (heuristic)
            if word[0].isupper() and m.start() > 0 and text[m.start() - 1] not in ".!?\n":
                return word
            # Only consider words we have candidates for
            cands = self.candidates(lw)
            if not cands:
                return word
            if rng.random() > prob:
                return word
            choice = rng.choice(cands)
            # preserve basic case
            if word.isupper():
                choice = choice.upper()
            elif word[0].isupper():
                choice = choice[0].upper() + choice[1:]
            replacements += 1
            return choice

        new_text = WORD_RE.sub(repl, text)
        return SynonymResult(text=new_text, replacements=replacements)
