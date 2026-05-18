import os,time,platform,json,math
import pytest
from engine import ROOT,Library,read_pages

@pytest.mark.skipif(os.getenv("FINSIGHT_SUITE")!="full",reason="full only")
def test_benchmark():
    pages=[]
    for i in range(250):
        for page in read_pages()[1:]:
            pages.append({**page,"doc":str(i)+page["doc"],"title":page["title"]+" unit "+str(i)})
    lib=Library(ROOT/".runtime/b",pages)
    raw=[]
    for i in range(110):
        q=["Orchid silicon","Cedar workforce","Harbor maintenance","Cedar risk","Harbor cash"][i%5]
        t=time.perf_counter_ns()
        hit=lib.search(q)
        elapsed=time.perf_counter_ns()-t
        assert hit
        if i>=10:
            raw.append(elapsed)
    result={"os":platform.platform(),"processor":platform.processor(),"pages":len(pages),
            "raw_ns":raw,"percentiles_ms":[sorted(raw)[math.ceil(len(raw)*p/100)-1]/1e6 for p in [50,95,99]]}
    (ROOT/".runtime/perf.json").write_text(json.dumps(result,indent=2))

