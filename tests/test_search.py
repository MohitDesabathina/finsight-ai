import os
import uuid
import json
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
import server
from engine import Library, ROOT, read_pages, table

@pytest.fixture(scope="session")
def index_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("ix")

@pytest.fixture(scope="module")
def db(index_dir):
    return Library(index_dir,read_pages())

def test_eval(db):
    values=[]
    for query,expected in json.loads((ROOT/"queries.json").read_text()):
        ids=[p["id"] for p in db.search(query)]
        rank=ids.index(expected)+1 if expected in ids else 0
        values.append((query,expected,rank))
    score=sum(1/r if r else 0 for _,_,r in values)/len(values)
    report={"queries":values,"mrr5":score,"recall5":sum(r>0 for _,_,r in values)/len(values)}
    (ROOT/".runtime/scores.json").write_text(json.dumps(report,indent=2))
    assert score>=.9 and report["recall5"]==1

def test_reopen(db,index_dir):
    path=index_dir
    before=(path/"current").read_bytes()
    assert Library(path,read_pages()).search("apple")[0]["page"]==29
    assert (path/"current").read_bytes()==before

def test_atomic(db,monkeypatch,index_dir):
    path=index_dir
    before=(path/"current").read_bytes()
    monkeypatch.setattr(os,"replace",lambda *_: (_ for _ in ()).throw(PermissionError()))
    with pytest.raises(PermissionError):
        Library(path,read_pages()[:-1])
    assert (path/"current").read_bytes()==before

def test_tables(db):
    assert db.search("Apple services")[0]["table"][2][1]=="96,169"
    with pytest.raises(ValueError):
        table("Name|Value\nA|B|C")

def test_concurrent(db):
    with ThreadPoolExecutor(4) as pool:
        assert all(h[0]["id"]=="orchid-3" for h in pool.map(db.search,["silicon shortages"]*12))

def test_api(monkeypatch):
    monkeypatch.setenv("FINSIGHT_PROBE",uuid.uuid4().hex)
    monkeypatch.setattr(server,"MODEL","")
    with TestClient(server.app) as client:
        for q in [""," \t","q"*201,"???"]:
            assert client.get("/search",params={"q":q}).status_code==422
        for q in ["lunar freight","Apple dividend 2099","Cedar profit 2040"]:
            assert client.get("/search",params={"q":q,"ask":True}).json()["answer"]=="Insufficient evidence."
        assert client.get("/page/apple-29").json()["page"]==29
        assert client.get("/page/unknown").status_code==404
        assert "Search only" in client.get("/search?q=apple&ask=true").json()["answer"]

def test_model_guard(db,monkeypatch):
    monkeypatch.setattr(server,"MODEL","test")
    query="Orchid silicon"
    hits=db.search(query)
    for reply,expected in [("unsupported","Insufficient"),(hits[0]["text"],"p. 3")]:
        def mock(*a,**kw):
            return server.httpx.Response(200,json={"response":reply},request=server.httpx.Request("POST","http://localhost"))
        monkeypatch.setattr(server.httpx.Client,"post",mock)
        assert expected in server.answer(query,hits)
