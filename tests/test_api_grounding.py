import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

import server


@pytest.fixture
def client(monkeypatch, tmp_path):
    marker = uuid.uuid4().hex
    monkeypatch.setenv("FINSIGHT_PROBE", marker)
    monkeypatch.setattr(server, "ROOT", tmp_path)
    monkeypatch.setattr(server, "MODEL", "")
    with TestClient(server.app) as session:
        assert server.app.state.index == tmp_path / ".runtime" / (marker + "-index")
        yield session
    assert not (tmp_path / ".runtime" / "index").exists()


def test_compare_and_filter(client):
    docs = client.get("/documents").json()
    assert sum(d["pages"] for d in docs["documents"]) == docs["pages"]
    result = client.get("/search", params=dict(q="revenue", doc="cedar")).json()
    assert result["version"] == docs["version"]
    assert result["hits"] and all(p["doc"] == "cedar" for p in result["hits"])
    assert client.get("/search?q=apple&doc=absent").status_code == 404
    comparison = client.get("/compare?left=cedar-2&right=orchid-2").json()
    assert comparison["left"]["id"] == "cedar-2"
    assert comparison["right"]["id"] == "orchid-2"
    assert dict(metric="Revenue", period="FY2024", left="163", right="142") in comparison["common"]
    assert client.get("/compare?left=absent&right=orchid-2").status_code == 404


def test_exact_table_evidence(client, monkeypatch):
    monkeypatch.setattr(server, "MODEL", "mock")
    services = "Services sales | 96,169 | 85,200 | 78,129"
    replies = iter(["Metric | FY2024 | FY2023 | FY2022",
                    "Product sales | 294,866 | 298,085 | 316,199",
                    services + "\n", services + "\u202e", services, services])

    def fake_post(self, url, **kwargs):
        assert url == "http://127.0.0.1:11434/api/generate"
        assert kwargs["json"]["options"]["num_predict"] <= 200
        return httpx.Response(200, json={"response": next(replies)}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    params = dict(q="Apple services FY2023", ask=True)
    for _ in range(4):
        result = client.get("/search", params=params).json()
        assert result["citation"] is None and result["answer"] == server.INSUFFICIENT
    result = client.get("/search", params=params).json()
    assert result["citation"]["line"] == services
    assert result["citation"]["id"] == "apple-29"
    assert any(e["value"] == "85,200" and e["period"] == "FY2023"
               for e in result["citation"]["values"])
    hits = result["hits"]
    hits[0]["evidence"][0]["value"] = "invented"
    assert server.answer(params["q"], hits) == server.INSUFFICIENT


def test_search_reopens_after_failure(client, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("private details")

    monkeypatch.setattr(server.library(), "search", fail)
    response = client.get("/search?q=apple")
    assert response.status_code == 503 and "private details" not in response.text
    assert client.get("/search?q=apple").json()["hits"][0]["id"] == "apple-29"


def test_transport_caps_and_closes(monkeypatch):
    stream = httpx.Response(200, stream=httpx.ByteStream(b"x" * 65537))
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", lambda *_: stream)
    with server.LocalTransport(trust_env=False) as transport:
        with pytest.raises(ValueError, match="too large"):
            transport.handle_request(httpx.Request("POST", "http://127.0.0.1/"))
    assert stream.is_closed

