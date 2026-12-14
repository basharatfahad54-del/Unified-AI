from app.processing.analyzer import analyze_text


def test_analyzer_detects_ai_tells():
    text = (
        "Great question! In conclusion, this is a testament to a robust and seamless solution. "
        "Moreover, it is important to note that experts say this will be a game changer."
    )
    result = analyze_text(text)
    assert result["word_count"] > 0
    assert result["ai_tell_score"] > 0
    names = {s["pattern"] for s in result["signals"]}
    assert "ai_vocabulary" in names
    assert "chatbot_residue" in names


def test_analyzer_clean_text_low_score():
    text = "I fixed the bug in the payment flow. The refund now shows up within two days."
    result = analyze_text(text)
    assert result["ai_tell_score"] < 40
