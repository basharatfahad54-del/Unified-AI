from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger()


@dataclass
class LocalModelResult:
    text: str
    model_name: str


class LocalModelManager:
    """Lazy loader for a local HuggingFace seq2seq paraphrase/humanization model.

    This is optional. When transformers/torch are not installed or no model is configured,
    the manager reports unavailable and the service can fall back to rule-based processing.
    """

    def __init__(self) -> None:
        self._model = None
        self._tokenizer = None
        self._pipeline = None
        self._model_name: str | None = None
        self._load_error: str | None = None

    @property
    def is_loaded(self) -> bool:
        return self._pipeline is not None

    @property
    def model_name(self) -> str | None:
        return self._model_name

    @property
    def load_error(self) -> str | None:
        return self._load_error

    def available(self) -> bool:
        settings = get_settings()
        return bool(settings.local_model_name.strip())

    def load(self) -> None:
        if self.is_loaded:
            return
        settings = get_settings()
        model_name = settings.local_model_name.strip()
        if not model_name:
            raise RuntimeError("No LOCAL_MODEL_NAME configured.")

        try:
            from transformers import pipeline  # type: ignore
        except Exception as e:
            self._load_error = f"transformers not installed: {e}"
            raise RuntimeError(self._load_error) from e

        try:
            logger.info("Loading local model: %s", model_name)
            # text2text-generation works for T5/FLAN/PEGASUS paraphrase models.
            self._pipeline = pipeline(
                "text2text-generation",
                model=model_name,
                tokenizer=model_name,
                device=-1 if settings.local_model_device.lower() == "cpu" else 0,
            )
            self._model_name = model_name
            self._load_error = None
            logger.info("Local model loaded: %s", model_name)
        except Exception as e:
            self._load_error = str(e)
            self._pipeline = None
            self._model_name = None
            raise

    def generate(self, text: str, *, style: str = "neutral", intensity: int = 70) -> LocalModelResult:
        if not self.is_loaded:
            self.load()
        assert self._pipeline is not None
        settings = get_settings()

        # Prompt format works reasonably for instruction-tuned T5/FLAN style models.
        prompt = (
            f"Rewrite the following text in a {style} human writing style. "
            f"Preserve meaning and facts. Humanization intensity: {intensity}/100. "
            f"Text: {text}"
        )
        max_len = max(64, min(settings.local_model_max_length, 1024))
        out = self._pipeline(
            prompt,
            max_length=max_len,
            num_return_sequences=1,
            do_sample=True,
            temperature=min(1.5, 0.4 + (intensity / 100.0) * 0.8),
            top_p=0.95,
        )
        if not out or not isinstance(out, list):
            raise RuntimeError("Local model returned no output.")
        generated = out[0].get("generated_text") or out[0].get("text")
        if not isinstance(generated, str) or not generated.strip():
            raise RuntimeError("Local model returned empty text.")
        return LocalModelResult(text=generated.strip(), model_name=self._model_name or "unknown")


# Singleton manager
_manager: LocalModelManager | None = None


def get_local_model_manager() -> LocalModelManager:
    global _manager
    if _manager is None:
        _manager = LocalModelManager()
    return _manager
