"""Offline lexical + vector retrieval over immutable page snapshots."""
import hashlib
import json
import math
import os
import re
import uuid
from collections import Counter, defaultdict
from pathlib import Path

import lancedb
import numpy as np
import pyarrow as pa

ROOT = Path(__file__).resolve().parent
STOP = set("of on a an and was is are were the how much what did in for to at from does report tell me about".split())
ALIASES = {"revenue":"sales", "income":"profit", "cash":"liquidity", "reserves":"liquidity",
           "employees":"workforce", "people":"workforce", "headcount":"workforce",
           "hazards":"risk", "risks":"risk", "research":"research", "r&d":"research",
           "vendors":"supplier", "suppliers":"supplier", "debt":"credit", "maturity":"matures",
           "earnings":"profit", "products":"product","millions":"million","revenues":"sales"}

TOKEN = re.compile(r"r&d|[a-z]+|-?\d+(?:,\d{3})*(?:\.\d+)?%?")

def tokens(text):
    # A grouped amount is one token. Percentages, signs and decimals remain material.
    return [w.replace(",", "") for w in TOKEN.findall(text.casefold())
            if w not in STOP and w != "fy"]

def concepts(text):
    return [ALIASES.get(w,w) for w in tokens(text)]

def embed(text):
    vector = np.zeros(384, dtype=np.float32)
    for word in concepts(text):
        n = int.from_bytes(hashlib.blake2s(word.encode(),digest_size=4).digest())
        vector[n % 384] += 1 if n & 512 else -1
    return (vector / max(float(np.linalg.norm(vector)),1)).tolist()

def table(text):
    rows = [[cell.strip() for cell in line.split("|")] for line in text.splitlines() if "|" in line]
    if rows and (len(rows)<2 or any(len(r)!=len(rows[0]) or not all(r) for r in rows)):
        raise ValueError("Malformed table")
    return rows

def passage(p):
    return " ".join(p[k] for k in ("title","heading","text"))

def read_pages():
    return json.loads((ROOT/"reports/pages.json").read_text(encoding="utf-8"))

def _contexts(page, rows):
    """Exactly one sentence or one cell is the grounding unit.

    A report's filing year cannot substitute for a column year. Likewise a
    table amount cannot be attributed to a metric from a different row.
    """
    title = page["title"]
    heading = page["heading"]
    row = -1
    for line in page["text"].splitlines():
        if "|" not in line:
            for sentence in re.split(r"(?<=[.!?])\s+", line.strip()):
                if sentence:
                    # A broad heading does not identify every number on a page.
                    context = " ".join((title, heading if not re.search(r"\d", sentence) else "", sentence))
                    yield set(concepts(context)), dict(line=line, row=None, column=None,
                                                       metric=None, period=None, value=None)
            continue
        row += 1
        if not row:
            continue
        label = rows[row][0]
        # Keep the entity but exclude fiscal years, unit numbers and form identifiers.
        entity = title.split("·", 1)[0]
        for col, value in enumerate(rows[row][1:], 1):
            period = rows[0][col]
            context = " ".join((entity, heading, rows[0][0], label, period, value))
            yield set(concepts(context)), dict(line=line, row=row, column=col, metric=label,
                                               period=period, value=value)


def _verified_matrix(index, expected):
    """Verify key-vector pairing, including same-length or shuffled corruption."""
    if index.count_rows() != len(expected):
        raise IOError("Snapshot count mismatch")
    loaded = index.to_arrow().combine_chunks()
    if not loaded.schema.equals(expected.schema, check_metadata=False):
        raise IOError("Snapshot schema mismatch")
    if not loaded.equals(expected, check_metadata=False):
        raise IOError("Snapshot content mismatch")
    vectors = loaded["vector"].chunk(0).values.to_numpy().reshape(len(expected), 384)
    vectors.setflags(write=False)
    return vectors


class Library:
    def __init__(self, folder, pages):
        self.pages = {}
        self.lexical = defaultdict(dict)
        self.length = {}
        self.terms = {}
        self.tables = {}
        self.contexts = {}
        self.passages = {}
        self.by_doc = defaultdict(list)
        for p in pages:
            if (not isinstance(p, dict) or type(p.get("page")) is not int or p["page"] < 1 or
                    not all(isinstance(p.get(f), str) and p[f].strip()
                            for f in ("doc", "title", "heading", "text", "source"))):
                raise ValueError("Invalid page")
            key = f"{p['doc']}-{p['page']}"
            if key in self.pages:
                raise ValueError("Duplicate page")
            self.pages[key] = p.copy()
        if not self.pages:
            raise ValueError("Empty collection")
        self.keys = sorted(self.pages)
        for i, key in enumerate(self.keys):
            p = self.pages[key]
            self.by_doc[p["doc"]].append(i)
            self.tables[key] = table(p["text"])
            self.contexts[key] = list(_contexts(p, self.tables[key]))
            self.passages[key] = passage(p).casefold()
            words = tokens(self.passages[key])
            self.terms[key] = {ALIASES.get(w,w) for w in words}
            self.length[key] = len(words)
            for word, count in Counter(words).items():
                self.lexical[word][key] = count
        self.avg = max(sum(self.length.values())/len(self.pages), 1.)
        self.version = hashlib.sha256(json.dumps(self.pages,sort_keys=True).encode()+b"v2").hexdigest()
        data = pa.table({"key":self.keys,
                         "vector":pa.array([embed(self.passages[k]) for k in self.keys],
                                           type=pa.list_(pa.float32(),384))})
        folder = Path(folder)
        folder.mkdir(exist_ok=True, parents=True)
        pointer = folder/"current"
        previous = ""
        if pointer.exists() and pointer.stat().st_size <= 128:
            previous = pointer.read_bytes().decode("ascii",errors="replace").strip()
        db = lancedb.connect(str(folder/"db"))
        if re.fullmatch(self.version+":p[a-f0-9]{16}", previous):
            self.index = db.open_table(previous.split(":")[1])
            self.vectors = _verified_matrix(self.index, data)
        else:
            name = "p"+uuid.uuid4().hex[:16]
            self.index = db.create_table(name, data)
            self.vectors = _verified_matrix(self.index, data)
            tmp = folder/(name+".tmp")
            tmp.write_text(self.version+":"+name,encoding="ascii")
            os.replace(tmp,pointer)

    def search(self, query, limit=5, doc=None):
        words = set(tokens(query))
        wanted = {ALIASES.get(w,w) for w in words}
        if not words or limit < 1 or (doc is not None and doc not in self.by_doc):
            return []
        lexical = Counter()
        for word in sorted(words):
            hits = self.lexical.get(word,{})
            weight = math.log(1+(len(self.pages)-len(hits)+0.5)/(len(hits)+0.5))
            for key,n in hits.items():
                if doc is None or self.pages[key]["doc"] == doc:
                    lexical[key] += weight*n*2.2/(n+1.2*(.25+.75*self.length[key]/self.avg))
        text_order = sorted(lexical, key=lambda k: (-lexical[k], k))[:40]
        # Exact cosine scan of the verified LanceDB snapshot, with stable key ties.
        scores = np.einsum("ij,j->i", self.vectors, np.asarray(embed(query), dtype=np.float32))
        if doc is None:
            top = np.argsort(-scores, kind="stable")[:40]
        else:
            indexes = np.asarray(self.by_doc[doc])
            top = indexes[np.argsort(-scores[indexes], kind="stable")[:40]]
        lexical_rank = {key:i for i,key in enumerate(text_order,1)}
        vector_rank = {self.keys[j]:i for i,j in enumerate(top,1)}
        hits = []
        for key in lexical_rank.keys() | vector_rank.keys():
            matched = self.terms[key] & wanted
            coverage = len(matched)/len(wanted)
            if coverage < .51:
                continue
            evidence = [item for context,item in self.contexts[key] if wanted <= context]
            evidence.sort(key=lambda item:item["row"] is None)
            lr, vr = lexical_rank.get(key), vector_rank.get(key)
            fusion = sum(1/(30+rank) for rank in (lr,vr) if rank)
            phrase = query.casefold() in self.passages[key]
            score = coverage + .12*phrase + fusion
            hits.append((not evidence,-score,key,matched,coverage,evidence,lr,vr))
        out = []
        for partial,_,key,matched,coverage,evidence,lr,vr in sorted(hits)[:limit]:
            missing = sorted(wanted-matched)
            if missing:
                reason = "Missing concepts: " + ", ".join(missing)
            elif partial:
                reason = "The terms occur on this page but no single sentence or table cell supports them together."
            elif evidence[0]["row"] is None:
                reason = "All concepts occur together in a sentence and its report context."
            else:
                reason = "All concepts match a table cell with its metric and period."
            out.append({**self.pages[key], "id":key, "supported":not partial,
                        "matched":sorted(matched), "missing":missing, "coverage":coverage,
                        "reason":reason, "lexicalRank":lr, "vectorRank":vr,
                        "table":[row.copy() for row in self.tables[key]],
                        "evidence":[item.copy() for item in evidence]})
        return out
