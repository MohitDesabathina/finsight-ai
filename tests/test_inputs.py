import subprocess
import sys
import uuid
from pathlib import Path
from engine import ROOT

def test_vendor_corruption():
    folder=ROOT/".runtime"/uuid.uuid4().hex
    folder.mkdir()
    script=folder/"setup.py"
    script.write_bytes((ROOT/"setup.py").read_bytes())
    for expected in ("FileNotFoundError","checksum mismatch"):
        failed=subprocess.run([sys.executable,"-IB",str(script),"offline"],capture_output=True,text=True)
        assert failed.returncode and expected in failed.stderr
        if expected=="FileNotFoundError":
            (folder/".runtime/vendor/react.js").write_bytes(b"bad bytes")


