from app.processing.pipeline import PipelineOptions, RuleBasedPipeline


def test_rule_pipeline_humanizes_text():
    pipeline = RuleBasedPipeline()
    text = (
        "Great question! In conclusion, it is important to delve into the comprehensive tapestry of modern AI. "
        "Moreover, this robust framework serves as a testament to innovation. "
        "Furthermore, it is worth noting that this approach is seamless."
    )
    result = pipeline.process(text, PipelineOptions(intensity=80, style="professional", seed=42))
    assert result.text
    assert result.text != text
    assert result.modifications > 0
    # chatbot residue should be removed
    assert "Great question" not in result.text
    # some AI words should be reduced
    lowered = result.text.lower()
    assert "delve into" not in lowered
    assert "comprehensive tapestry" not in lowered


def test_pipeline_preserves_protected_terms():
    pipeline = RuleBasedPipeline()
    text = "Furthermore, the ResNet-50 model provides a robust framework for image classification."
    result = pipeline.process(
        text,
        PipelineOptions(intensity=80, protected_terms=["ResNet-50"], seed=1),
    )
    assert "ResNet-50" in result.text


def test_pipeline_empty_safe():
    pipeline = RuleBasedPipeline()
    result = pipeline.process("Hello world.", PipelineOptions(intensity=10, seed=1))
    assert result.text
