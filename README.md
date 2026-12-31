# FinSight AI

Search local financial reports and trace an answer back to its source page. The retrieval engine combines BM25 with hashed vector search and checks proposed answers against retrieved text. A matching passage can still be irrelevant.

[Implementation](engine.py) · [Tests](tests/test_grounding.py) · [Architecture](ARCHITECTURE.md) · [Benchmark](BENCHMARK.md) · [CI runs](https://github.com/MohitDesabathina/finsight-ai/actions/workflows/ci.yml)

[Regression test](https://github.com/MohitDesabathina/finsight-ai/blob/cdba03813c0c4fef36ae720b713ff491b436785e/tests/test_grounding.py#L37) · Check what happens when a proposed answer combines claims that no single source line supports.

> **Project history.** The [filing search specification](https://github.com/MohitDesabathina/finsight-ai/blob/4a169b8d630470719a48a69db93903def9ad2e70/SPEC.md#L1) records December 29, 2026 as the implementation date. Commit dates include reconstructed milestones. Published on GitHub in December 2026. [Development notes](STATUS.md) explain the dates and the scope of the tests.

## Local setup

Use Python 3.14.11 x64. Set PYTHON to its executable if python is not available on PATH. Run setup.bat then run.bat. Open the printed local URL and stop with Ctrl+C. Search for Cedar workforce or Apple services, select a page and inspect its table. Only the external filing link needs internet after setup. No query logs. Use synthetic queries on a trusted device.

Windows verification uses verify.bat fast, verify.bat full and .venv\Scripts\python.exe probe.py with Edge. Run pwsh -File release.ps1 from the app in the repository for deterministic packaging. Use -Online for new downloads. For offline setup copy .runtime/vendor and .runtime/wheels from the same platform after online setup, then run setup.bat offline. Keep caches out of source ZIPs. macOS counterparts sh setup.sh, sh run.sh and sh verify.sh fast or full use python3.14 or PYTHON. macOS not runtime-verified.

To enable extractive answers, set FINSIGHT_MODEL to an already installed local Ollama model served on 127.0.0.1:11434. This sends the query and top passage to that local server. Use only trusted offline models. No automatic model downloads. Without a model the UI offers search only. Tables are selected figures. Always verify the original source.

## Evidence search and export
Use Report to restrict search, then inspect matched terms and individual evidence. Pin a page, search again and export both citations as JSON. Exports include your search terms. Check original source units. The optional model was tested with mocked responses. Run verify.bat full and .venv\Scripts\python.exe probe.py for the Windows suite and isolated restart test.
