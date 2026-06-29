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







