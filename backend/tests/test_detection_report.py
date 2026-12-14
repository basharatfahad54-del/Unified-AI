import io
import re

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app

client = TestClient(app)


def _sample_document() -> str:
    paragraphs = []
    for index in range(1, 7):
        paragraphs.append(
            f"Section {index} overview\n"
            f"Moreover, this robust framework serves as a testament to innovation in section {index}. "
            f"Furthermore, experts say that leveraging cutting-edge methodologies can facilitate a seamless experience. "
            f"I walked to the café and bought two apples for my neighbour. "
            f"In conclusion, it is worth noting that this game-changing approach will transform the landscape. "
            f"The rain stopped around noon, so the children played outside until dinner \u2014 a small mercy. "
            f"Marker sentence {index} closes this section with a concrete detail."
        )
    return "\n\n".join(paragraphs)


def test_detection_exposes_offsets_paragraphs_and_metrics():
    text = _sample_document()
    response = client.post("/v1/detect", json={"text": text, "include_sentences": True})
    assert response.status_code == 200
    data = response.json()

    assert data["source_text"] == text
    assert data["sentence_count"] == len(data["sentence_analysis"])
    assert len(data["paragraph_analysis"]) == data["paragraph_count"]
    assert data["technical_analysis"]["total_word_count"] == data["word_count"]

    for sentence in data["sentence_analysis"]:
        assert text[sentence["start"]: sentence["end"]] == sentence["text"]
        assert 0 <= sentence["paragraph_index"] < len(data["paragraph_analysis"])

    for paragraph in data["paragraph_analysis"]:
        assert text[paragraph["start"]: paragraph["end"]] == paragraph["text"]
        assert paragraph["label"] in {"strong_ai", "mixed", "weak_ai", "human_like"}

    distribution = data["sentence_label_distribution"]
    assert sum(distribution.values()) == len(data["sentence_analysis"])
    assert data["mixed_likelihood"] == data["sentence_label_percentages"]["mixed"]
    assert isinstance(data["technical_analysis"]["vocabulary_diversity_percent"], float)


def test_report_reproduces_web_analysis_and_full_source():
    text = _sample_document()
    detection = client.post(
        "/v1/detect", json={"text": text, "include_sentences": True}
    ).json()
    report_id = "UAH-20261214-ABC12345"

    response = client.post(
        "/v1/reports/generate",
        json={
            "title": "AI Content Detection Report",
            "filename": "sample.docx",
            "text": text,
            "detection": detection,
            "report_id": report_id,
            "analyzed_at": detection["analyzed_at"],
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"

    reader = PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) >= 4
    raw = "\n".join((page.extract_text() or "") for page in reader.pages)
    normalized = re.sub(r"\s+", "", raw)

    # Every analyzed sentence must appear in full somewhere in the report.
    for sentence in detection["sentence_analysis"]:
        needle = re.sub(r"\s+", "", sentence["text"])
        assert needle in normalized, sentence["text"][:80]

    # The same headline scores and identifiers used by the web UI must be present.
    assert f"{detection['ai_likelihood']:.1f}%" in raw
    assert f"{detection['human_likelihood']:.1f}%" in raw
    assert report_id in raw
    assert "Complete Original Content" in raw
    assert "Sentence-by-Sentence Analysis" not in raw
    assert "Paragraph Analysis" not in raw
    assert "Technical Analysis" in raw
    assert "Page 1 of" in raw
    assert "café" in raw
    assert "\u2014" in raw
