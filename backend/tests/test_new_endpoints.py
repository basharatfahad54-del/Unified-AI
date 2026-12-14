from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_detect_endpoint():
    r = client.post('/v1/detect', json={'text': 'Moreover, this robust solution is a game changer. In conclusion, it delves into the tapestry.', 'include_sentences': True})
    assert r.status_code == 200
    d = r.json()
    assert 'ai_likelihood' in d
    assert 'sentence_analysis' in d
    assert d['classification']


def test_extract_txt_endpoint():
    files = {'file': ('note.txt', b'Hello world. This is a test.', 'text/plain')}
    r = client.post('/v1/documents/extract', files=files)
    assert r.status_code == 200
    d = r.json()
    assert d['file_type'] == 'txt'
    assert d['word_count'] > 0


def test_report_generation():
    det = client.post('/v1/detect', json={'text': 'Moreover, this robust solution is a game changer.', 'include_sentences': True}).json()
    r = client.post('/v1/reports/generate', json={'title': 'Test', 'filename': 'x.txt', 'text': 'sample', 'detection': det})
    assert r.status_code == 200
    assert r.headers['content-type'] == 'application/pdf'
    assert len(r.content) > 1000


def test_history_endpoint():
    r = client.get('/v1/history')
    assert r.status_code == 200
    assert 'items' in r.json()
