from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_config():
    r = client.get("/v1/config")
    assert r.status_code == 200
    data = r.json()
    assert "rule" in data["supported_modes"]
    assert data["llm_configured"] is False


def test_analyze_endpoint():
    r = client.post("/v1/analyze", json={"text": "Moreover, this robust solution is a game changer. It is important to note that it works."})
    assert r.status_code == 200
    data = r.json()
    assert "ai_tell_score" in data
    assert data["word_count"] > 0


def test_humanize_rule_endpoint():
    payload = {
        "text": "Great question! In conclusion, it is important to delve into this robust framework. Moreover, it is seamless.",
        "options": {"mode": "rule", "intensity": 75, "style": "professional", "seed": 42},
    }
    r = client.post("/v1/humanize", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["mode_used"] == "rule"
    assert data["humanized_text"]
    assert data["humanized_text"] != data["original_text"]
    assert "Great question" not in data["humanized_text"]


def test_humanize_hybrid_without_llm_falls_back_to_rule():
    payload = {
        "text": "Furthermore, this comprehensive tapestry provides a robust framework for success.",
        "options": {"mode": "hybrid", "intensity": 70, "style": "neutral", "seed": 7},
    }
    r = client.post("/v1/humanize", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["mode_used"] == "hybrid"
    # Should have warning about no LLM configured
    assert any("rule-based" in w.lower() or "llm" in w.lower() for w in data["warnings"])


def test_batch_humanize():
    payload = {
        "items": [
            {"text": "Moreover, this is a robust solution.", "options": {"mode": "rule", "seed": 1}},
            {"text": "In conclusion, we need to delve into the data.", "options": {"mode": "rule", "seed": 2}},
        ]
    }
    r = client.post("/v1/humanize/batch", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert len(data["results"]) == 2
    assert all(item["success"] for item in data["results"])


def test_empty_text_rejected():
    r = client.post("/v1/humanize", json={"text": "", "options": {"mode": "rule"}})
    assert r.status_code == 422
