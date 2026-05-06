import json
import lancedb
import pyarrow as pa
import pytest
from engine import Library, read_pages


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    return Library(tmp_path_factory.mktemp("ev"), read_pages())


@pytest.mark.parametrize("query,period,column,value",[
    ("Apple services sales FY2023 85,200","FY2023",2,"85,200"),
    ("Apple services revenue 2024 96169","FY2024",1,"96,169"),
    ("Apple services 2022","FY2022",3,"78,129"),
])
def test_exact_table_evidence(library, query, period, column, value):
    hit = library.search(query)[0]
    assert hit["supported"] and hit["coverage"] == 1 and not hit["missing"]
    cell, = hit["evidence"]
    assert cell["line"] in hit["text"].splitlines()
    assert cell["row"] == 2 and cell["metric"] == "Services sales"
    assert cell["column"] == column and cell["period"] == period
    assert hit["table"][2][column] == cell["value"] == value
    assert hit["lexicalRank"] == 1 and hit["vectorRank"] is not None
    json.dumps(hit, allow_nan=False)


@pytest.mark.parametrize("query",[
    "Apple services 2023 96,169", "Apple services 2024 85,200",
    "Apple services sales FY2024 294866", "Apple services 96", "Apple services 169",
    "Apple services 2024 -96169", "Apple services 2024 96169%",
    "Orchid cash 2029", "Cedar revenue 130", "Cedar Harbor revenue",
    "Cedar workforce 521", "Orchid solar cash 2099",
])
def test_mixed_claims_have_no_grounded_line(library, query):
    hits = library.search(query)
    assert all(not hit["supported"] and not hit["evidence"] for hit in hits)
    assert all(hit["reason"] for hit in hits)


def test_coverage_explains_cross_column_claim_and_missing_terms(library):
    hit = library.search("Apple services 2023 96169")[0]
    assert hit["coverage"] == 1 and not hit["missing"] and "single" in hit["reason"]
    hit = library.search("Apple services 2099")[0]
    assert hit["missing"] == ["2099"] and hit["coverage"] == pytest.approx(2/3)
    assert library.search("revenue", doc="unknown") == []
    result = library.search("revenue", doc="harbor")
    assert result and all(hit["doc"] == "harbor" for hit in result)
    assert result[0]["evidence"][0]["value"] == "130"


def test_stable_input_order_and_immutable_response(tmp_path):
    pages = read_pages()
    a = Library(tmp_path, pages)
    before = a.search("revenue")
    b = Library(tmp_path, pages[::-1])
    assert b.version == a.version
    assert b.search("revenue") == before
    before[0]["evidence"][0]["line"] = "changed"
    before[0]["table"][1][1] = "changed"
    assert a.search("revenue") == b.search("revenue")


def test_equal_length_vector_corruption_rejected(tmp_path):
    pages = read_pages()
    lib = Library(tmp_path, pages)
    db = lancedb.connect(str(tmp_path/"db"))
    name = "p" + "a"*16
    data = pa.table({"key":lib.keys,
                     "vector":pa.array([[0.]*384]*len(pages), type=pa.list_(pa.float32(),384))})
    db.create_table(name, data)
    pointer = tmp_path/"current"
    pointer.write_text(lib.version+":"+name, encoding="ascii")
    with pytest.raises(IOError, match="Snapshot"):
        Library(tmp_path, pages)
    assert pointer.read_text() == lib.version+":"+name
