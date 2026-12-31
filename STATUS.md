# Development notes

GitHub records December 30, 2026 (UTC) as the creation date of this repository. Earlier commit dates include reconstructed milestones and cannot establish the original development timeline. For example, the [version of SPEC.md recorded on 2026-02-13](https://github.com/MohitDesabathina/finsight-ai/blob/4a169b8d630470719a48a69db93903def9ad2e70/SPEC.md) contains a reference to 2026-12-29.

Earlier work logs refer to “Agent 2.” The [documentation change](https://github.com/MohitDesabathina/finsight-ai/commit/c661830a057f57ff111bfa939dd893d7f56d17bc) preserves the original wording in its diff. That label does not identify the author of individual code changes.

OpenAI Codex assisted with documentation and CI configuration. See the [workflow](.github/workflows/ci.yml) for the checks it runs and [GitHub Actions](https://github.com/MohitDesabathina/finsight-ai/actions/workflows/ci.yml) for results by commit. The [benchmark notes](BENCHMARK.md) describe the available measurements.

## Historical log

The entries below retain the original build notes. Pending tasks, local paths and packaging results reflect those runs. Some referenced files are outside this repository. Follow the [README](README.md) for current instructions.

# IMPLEMENTING | New application. Specification reviewed. Next resolve Python 3.14 wheels and React.
Python 3.14.11 pip wheel download --require-hashes exit 0. 33 dependencies. LanceDB initial IO error 3 corrected by compact table names. Search smoke exit 0. Next tests.
python -m pytest -q exit 0, 7 passed in 1.98s, one TestClient deprecation. 12 queries MRR@5 and Recall@5 1.0. Added UI and scripts. Next run launcher.
verify.bat full 8 passed in 6.38s. probe.py exit 0 launcher twice 4.216s and 13.149s. Inspected light and dark screenshots. audit.ps1 OSV 35 entries zero reported findings. Next Unicode clean build.
Initial clean run 9bc0eb1 exit 0 setup 109.905 fast 23.845 full 24.101 launcher 48.475s. Not offline proof because PowerShell split offline into letters. Driver now binds string array and setup rejects invalid options. Additional cache and index tests 2 passed 9.50s.

## VERIFYING | Independent audit pending
pwsh -File release.ps1 exit 0 .release/600e4a5. setup.bat offline 40.442s with local wheel links only. verify.bat fast 33.385s 9 passed 1 benchmark skipped. verify.bat full 14.733s 10 passed. One Starlette TestClient deprecation. probe.py exit 0 in 17.148s with both launches exit 0. Before/after SHA256 6272F00F4890839DB358799F71C62FB2356C785C5A7FF85B4FA2A99780D7CF21. source-1.zip and source-2.zip SHA256 7ECF53901CEAECBB2D7B21A6A2C52DD51DD9B62C128CA2238C6E2D080765796B.
node ../../.tools-reverse/keyboard38.cjs initial exit 1 from browser profile colliding with stop marker. Isolated profile rerun exit 0. Five focus checks and supplier risk query passed. See .release/keyboard2.log. Read source-1.zip against before.sha256 and repeat on clean Windows. Review true cold online setup, broader SEC coverage, live model, corruption handling and Mac separately. Only this log appended since packaging.
The original ZIPs and TRANSFER.sha256 predate these changes.
