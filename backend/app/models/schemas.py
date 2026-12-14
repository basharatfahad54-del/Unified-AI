from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str
    version: str


class HumanizeOptions(BaseModel):
    intensity: int = Field(default=70, ge=10, le=100, description="Humanization aggressiveness (10-100).")
    style: Literal["academic", "professional", "casual", "conversational", "technical", "neutral"] = "neutral"
    mode: Literal["rule", "llm", "hybrid", "local_model"] = "hybrid"
    preserve_meaning: bool = True
    preserve_formatting: bool = True
    enable_synonyms: bool = True
    enable_phrase_rewrite: bool = True
    enable_ai_tell_scrubber: bool = True
    enable_contraction: bool = True
    enable_discourse_rotate: bool = True
    enable_sentence_variation: bool = True
    enable_ngram_audit: bool = True
    protected_terms: list[str] = Field(default_factory=list)
    seed: Optional[int] = Field(default=None, description="Seed for deterministic rule-based behavior.")


class HumanizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500000)
    options: HumanizeOptions = Field(default_factory=HumanizeOptions)


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500000)


class PatternMatch(BaseModel):
    pattern: str
    count: int
    examples: list[str] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    char_count: int
    word_count: int
    sentence_count: int
    paragraph_count: int
    ai_tell_score: float = Field(description="Heuristic 0-100 score; higher means more AI-like signals detected.")
    signals: list[PatternMatch] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class HumanizeResponse(BaseModel):
    success: bool = True
    original_text: str
    humanized_text: str
    mode_used: str
    word_count_original: int
    word_count_humanized: int
    modifications_count: int
    applied_stages: list[str] = Field(default_factory=list)
    telemetry: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class BatchHumanizeRequest(BaseModel):
    items: list[HumanizeRequest] = Field(..., min_length=1, max_length=50)


class BatchHumanizeResponse(BaseModel):
    success: bool = True
    results: list[HumanizeResponse]


class ConfigResponse(BaseModel):
    app: str
    version: str
    defaults: dict[str, Any]
    llm_configured: bool
    local_model_configured: bool
    supported_modes: list[str]
    supported_styles: list[str]


class ErrorResponse(BaseModel):
    detail: str


class SentenceAnalysis(BaseModel):
    index: int
    text: str
    ai_likelihood: float
    label: Literal["strong_ai", "mixed", "weak_ai", "human_like"]
    signals: list[str] = Field(default_factory=list)
    start: int = 0
    end: int = 0
    paragraph_index: int = 0
    word_count: int = 0
    explanation: str = ""


class ParagraphAnalysis(BaseModel):
    index: int
    text: str
    start: int = 0
    end: int = 0
    ai_likelihood: float = 0.0
    label: Literal["strong_ai", "mixed", "weak_ai", "human_like"] = "human_like"
    signals: list[str] = Field(default_factory=list)
    sentence_count: int = 0
    word_count: int = 0
    explanation: str = ""


class DetectionRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500000)
    include_sentences: bool = True


class DetectionResponse(BaseModel):
    success: bool = True
    source_text: str = ""
    analyzed_at: str = ""
    ai_likelihood: float
    human_likelihood: float
    mixed_likelihood: float = 0.0
    classification: Literal["strong_ai_signals", "mixed_signals", "weak_ai_signals", "mostly_human_like"]
    confidence_note: str
    word_count: int
    char_count: int
    sentence_count: int
    paragraph_count: int
    signals: list[PatternMatch] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    sentence_analysis: list[SentenceAnalysis] = Field(default_factory=list)
    paragraph_analysis: list[ParagraphAnalysis] = Field(default_factory=list)
    sentence_label_distribution: dict[str, int] = Field(default_factory=dict)
    sentence_label_percentages: dict[str, float] = Field(default_factory=dict)
    technical_analysis: dict[str, Any] = Field(default_factory=dict)
    highlighted_segments: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    summary: str


class DocumentExtractResponse(BaseModel):
    filename: str
    file_type: str
    char_count: int
    word_count: int
    page_count: Optional[int] = None
    text: str
    warnings: list[str] = Field(default_factory=list)


class ReportRequest(BaseModel):
    title: str = "AI Writing Analysis Report"
    filename: str = "pasted-text.txt"
    text: str
    detection: DetectionResponse
    report_id: Optional[str] = None
    analyzed_at: Optional[str] = None


class HistoryItem(BaseModel):
    id: str
    created_at: str
    operation_type: str
    filename: Optional[str] = None
    mode: Optional[str] = None
    style: Optional[str] = None
    word_count: int = 0
    status: str = "completed"
    summary: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
