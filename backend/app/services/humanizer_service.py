from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.schemas import AnalyzeResponse, HumanizeOptions, HumanizeResponse
from app.processing.analyzer import analyze_text
from app.processing.pipeline import PipelineOptions, RuleBasedPipeline
from app.processing.text_utils import chunk_text, word_count
from app.services.llm_rewriter import rewrite_with_llm
from app.services.model_manager import get_local_model_manager

logger = get_logger()


class HumanizerService:
    def __init__(self) -> None:
        self.rule_pipeline = RuleBasedPipeline()

    async def analyze(self, text: str) -> AnalyzeResponse:
        data = analyze_text(text)
        return AnalyzeResponse(**data)

    def _rule_options(self, options: HumanizeOptions) -> PipelineOptions:
        settings = get_settings()
        return PipelineOptions(
            intensity=options.intensity,
            style=options.style,
            preserve_formatting=options.preserve_formatting,
            enable_synonyms=options.enable_synonyms,
            enable_phrase_rewrite=options.enable_phrase_rewrite,
            enable_ai_tell_scrubber=options.enable_ai_tell_scrubber,
            enable_contraction=options.enable_contraction,
            enable_discourse_rotate=options.enable_discourse_rotate,
            enable_sentence_variation=options.enable_sentence_variation,
            enable_ngram_audit=options.enable_ngram_audit,
            protected_terms=options.protected_terms,
            seed=options.seed,
            chunk_size_chars=settings.chunk_size_chars,
            chunk_overlap_chars=settings.chunk_overlap_chars,
        )

    async def _humanize_rule(self, text: str, options: HumanizeOptions) -> tuple[str, list[str], dict[str, Any], int]:
        result = self.rule_pipeline.process(text, self._rule_options(options))
        return result.text, result.stages, result.telemetry, result.modifications

    async def _humanize_llm(self, text: str, options: HumanizeOptions) -> tuple[str, list[str], dict[str, Any], int]:
        settings = get_settings()
        # chunk for safety
        chunks = chunk_text(text, min(settings.chunk_size_chars, 3500), 0)
        outputs: list[str] = []
        usage_total: dict[str, Any] = {}
        model_used = None
        for chunk in chunks:
            res = await rewrite_with_llm(
                chunk,
                style=options.style,
                intensity=options.intensity,
                preserve_meaning=options.preserve_meaning,
            )
            outputs.append(res["text"])
            model_used = res.get("model", model_used)
            usage = res.get("usage") or {}
            for k, v in usage.items():
                if isinstance(v, (int, float)):
                    usage_total[k] = usage_total.get(k, 0) + v
        merged = "\n\n".join(outputs).strip()
        telemetry = {"llm_model": model_used, "chunks": len(chunks), "usage": usage_total}
        # modifications unknown precisely; estimate by diffing word count delta not great. Use 1.
        return merged, ["llm_rewrite"], telemetry, 1

    async def _humanize_local_model(self, text: str, options: HumanizeOptions) -> tuple[str, list[str], dict[str, Any], int]:
        settings = get_settings()
        manager = get_local_model_manager()
        chunks = chunk_text(text, min(settings.chunk_size_chars, 1200), 0)
        outputs: list[str] = []
        model_name = None
        for chunk in chunks:
            res = manager.generate(chunk, style=options.style, intensity=options.intensity)
            outputs.append(res.text)
            model_name = res.model_name
        merged = "\n\n".join(outputs).strip()
        telemetry = {"local_model": model_name, "chunks": len(chunks)}
        return merged, ["local_model_rewrite"], telemetry, 1

    async def humanize(self, request_text: str, options: HumanizeOptions) -> HumanizeResponse:
        settings = get_settings()
        original = request_text
        if len(original) > settings.max_input_chars:
            raise ValueError(f"Input too large ({len(original)} chars). Max allowed is {settings.max_input_chars}.")

        mode = options.mode or settings.default_mode
        warnings: list[str] = []
        applied_stages: list[str] = []
        telemetry: dict[str, Any] = {"requested_mode": mode}
        modifications = 0
        humanized = original

        try:
            if mode == "rule":
                humanized, applied_stages, t, modifications = await self._humanize_rule(original, options)
                telemetry.update(t)

            elif mode == "llm":
                humanized, applied_stages, t, modifications = await self._humanize_llm(original, options)
                telemetry.update(t)

            elif mode == "local_model":
                humanized, applied_stages, t, modifications = await self._humanize_local_model(original, options)
                telemetry.update(t)

            elif mode == "hybrid":
                # Step 1: rule-based pass (always available)
                rule_text, rule_stages, rule_t, rule_mods = await self._humanize_rule(original, options)
                applied_stages.extend(rule_stages)
                telemetry["rule"] = rule_t
                modifications += rule_mods
                humanized = rule_text

                # Step 2: LLM or local model refinement if available
                llm_used = False
                if settings.llm_api_key.strip():
                    try:
                        llm_text, llm_stages, llm_t, llm_mods = await self._humanize_llm(humanized, options)
                        humanized = llm_text
                        applied_stages.extend(llm_stages)
                        telemetry["llm"] = llm_t
                        modifications += llm_mods
                        llm_used = True
                    except Exception as e:
                        logger.warning("Hybrid LLM step failed, keeping rule-based output: %s", e)
                        warnings.append(f"LLM refinement skipped: {e}")
                elif get_local_model_manager().available():
                    try:
                        local_text, local_stages, local_t, local_mods = await self._humanize_local_model(humanized, options)
                        humanized = local_text
                        applied_stages.extend(local_stages)
                        telemetry["local_model"] = local_t
                        modifications += local_mods
                        llm_used = True
                    except Exception as e:
                        logger.warning("Hybrid local-model step failed, keeping rule-based output: %s", e)
                        warnings.append(f"Local model refinement skipped: {e}")
                else:
                    warnings.append(
                        "Hybrid mode ran rule-based processing only (no LLM_API_KEY and no LOCAL_MODEL_NAME configured)."
                    )

                telemetry["hybrid_refinement_used"] = llm_used
            else:
                raise ValueError(f"Unsupported mode: {mode}")

        except Exception:
            # For rule mode, don't swallow. For others, bubble up.
            raise

        # Safety: never return empty
        if not humanized.strip():
            humanized = original
            warnings.append("Processing produced empty output; original text was returned.")

        return HumanizeResponse(
            success=True,
            original_text=original,
            humanized_text=humanized,
            mode_used=mode,
            word_count_original=word_count(original),
            word_count_humanized=word_count(humanized),
            modifications_count=modifications,
            applied_stages=applied_stages,
            telemetry=telemetry,
            warnings=warnings,
        )


_service: HumanizerService | None = None


def get_humanizer_service() -> HumanizerService:
    global _service
    if _service is None:
        _service = HumanizerService()
    return _service
