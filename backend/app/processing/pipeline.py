import random
from dataclasses import dataclass, field

from app.processing.ai_tell_scrubber import scrub_ai_tells
from app.processing.ngram_auditor import disrupt_repeated_ngrams, find_repeated_ngrams
from app.processing.syntax_transforms import (
    apply_contraction_style,
    reduce_repeated_sentence_starts,
    rotate_discourse_markers,
    vary_sentence_lengths,
)
from app.processing.synonym_substituter import SynonymSubstituter
from app.processing.text_utils import (
    chunk_text,
    normalize_whitespace,
    protect_terms,
    restore_terms,
    word_count,
)


@dataclass
class PipelineOptions:
    intensity: int = 70
    style: str = "neutral"
    preserve_formatting: bool = True
    enable_synonyms: bool = True
    enable_phrase_rewrite: bool = True
    enable_ai_tell_scrubber: bool = True
    enable_contraction: bool = True
    enable_discourse_rotate: bool = True
    enable_sentence_variation: bool = True
    enable_ngram_audit: bool = True
    protected_terms: list[str] = field(default_factory=list)
    seed: int | None = None
    chunk_size_chars: int = 2800
    chunk_overlap_chars: int = 200


@dataclass
class PipelineResult:
    text: str
    modifications: int
    stages: list[str]
    telemetry: dict


class RuleBasedPipeline:
    def __init__(self) -> None:
        self.synonyms = SynonymSubstituter()

    def process(self, text: str, options: PipelineOptions) -> PipelineResult:
        rng = random.Random(options.seed)
        original = text
        working = text if options.preserve_formatting else normalize_whitespace(text)
        working = working.replace("\r\n", "\n").replace("\r", "\n")

        # Protect terms
        protected, mapping = protect_terms(working, options.protected_terms)

        chunks = chunk_text(protected, options.chunk_size_chars, options.chunk_overlap_chars)
        processed_chunks: list[str] = []
        total_mods = 0
        stages: list[str] = []
        stage_counts: dict[str, int] = {}

        def mark(stage: str, n: int = 1):
            nonlocal total_mods
            if n <= 0:
                return
            total_mods += n
            stage_counts[stage] = stage_counts.get(stage, 0) + n
            if stage not in stages:
                stages.append(stage)

        for idx, chunk in enumerate(chunks):
            local_rng = random.Random((options.seed or 0) + idx) if options.seed is not None else rng
            out = chunk

            if options.enable_ai_tell_scrubber or options.enable_phrase_rewrite:
                scrub = scrub_ai_tells(out, intensity=options.intensity, seed=local_rng.randint(0, 10_000_000))
                out = scrub.text
                mark("ai_tell_scrub_phrase_rewrite", scrub.replacements)

            if options.enable_discourse_rotate:
                out2, n = rotate_discourse_markers(out, options.style, options.intensity, local_rng)
                out = out2
                mark("discourse_rotation", n)

            if options.enable_sentence_variation:
                out2, n = vary_sentence_lengths(out, options.intensity, local_rng)
                out = out2
                mark("sentence_variation", n)
                out2, n = reduce_repeated_sentence_starts(out, options.intensity, local_rng)
                out = out2
                mark("sentence_start_variation", n)

            if options.enable_contraction:
                out2, n = apply_contraction_style(out, options.style, options.intensity, local_rng)
                out = out2
                mark("contraction_style", n)

            if options.enable_synonyms:
                syn = self.synonyms.substitute(
                    out,
                    intensity=options.intensity,
                    seed=local_rng.randint(0, 10_000_000),
                    protected=set(options.protected_terms),
                )
                out = syn.text
                mark("synonym_substitution", syn.replacements)

            if options.enable_ngram_audit:
                out2, n = disrupt_repeated_ngrams(out, n=5)
                out = out2
                mark("ngram_audit_disruption", n)

            # Final cleanup
            out = normalize_whitespace(out) if not options.preserve_formatting else out.strip()
            processed_chunks.append(out)

        # Merge chunks. For overlapping chunks we did a naive overlap; de-dup on merge boundaries.
        merged = _merge_chunks(processed_chunks, options.chunk_overlap_chars)
        merged = restore_terms(merged, mapping)
        merged = merged.strip()

        post_ngrams = find_repeated_ngrams(merged, n=5, min_repeats=2)
        telemetry = {
            "chunk_count": len(chunks),
            "stage_counts": stage_counts,
            "wordnet_enabled": self.synonyms.using_wordnet,
            "repeated_ngrams_remaining": len(post_ngrams),
            "seed": options.seed,
        }
        # If nothing changed, return original (but normalized spacing)
        if merged == original.strip():
            # still may have whitespace normalization difference
            pass
        return PipelineResult(text=merged, modifications=total_mods, stages=stages, telemetry=telemetry)


def _merge_chunks(chunks: list[str], overlap: int) -> str:
    if not chunks:
        return ""
    if len(chunks) == 1:
        return chunks[0]
    merged = chunks[0]
    for i in range(1, len(chunks)):
        nxt = chunks[i]
        # Try to remove duplicated overlap prefix
        if overlap > 0:
            max_ol = min(overlap * 2, len(merged), len(nxt))
            found = 0
            # look for longest suffix of merged that matches prefix of nxt
            for size in range(max_ol, 20, -1):
                if merged.endswith(nxt[:size]):
                    found = size
                    break
            if found:
                merged = merged + nxt[found:]
                continue
        # fallback: join with paragraph break if not already
        if merged.endswith("\n\n") or nxt.startswith("\n\n"):
            merged = merged + nxt
        else:
            merged = merged + "\n\n" + nxt
    # de-dup accidental triple blank lines
    while "\n\n\n" in merged:
        merged = merged.replace("\n\n\n", "\n\n")
    return merged.strip()
