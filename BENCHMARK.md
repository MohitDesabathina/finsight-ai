# Local retrieval

The [CI workflow](.github/workflows/ci.yml) measures the following operation on a shared GitHub runner.

**Search the repeated-topic corpus** · 100 samples from `.runtime/perf.json`.

Open a successful [workflow run](https://github.com/MohitDesabathina/finsight-ai/actions/workflows/ci.yml) to see p50, p95 and p99 in milliseconds. The summary sorts nanoseconds and takes one-based rank `ceil(n × p / 100)`. The measurement step also prints the numeric samples in its log. Timing varies with runner load. The check validates the sample count and format, without a latency threshold.

## Historical workstation results

The original raw files are unavailable in this checkout. The figures below describe a separate run and cannot be verified from the new CI timings.

Windows x64, Intel Core i5-12500T, Python 3.14.11. verify.bat full builds 3,000 synthetic pages by repeating 12 topics with distinct unit identifiers. Five query types, 10 warmups, 100 serial calls. Nearest-rank p50 16.4849 ms, p95 22.8803 ms, p99 26.8832 ms. Excludes startup, HTTP and generation. The full suite writes `.runtime/perf.json` with `raw_ns` and `percentiles_ms`. This measures duplicated-topic scale. Ranking quality on 12 curated queries over the 13 original pages is recorded separately in `.runtime/scores.json`. No large-corpus accuracy claim.

Run `verify.bat full` after setup on Windows. `test_eval` writes reciprocal rank and recall at five. `test_benchmark` checks that each query returns a hit. The original local `evidence` files are absent from the checkout, so the latency figures above are historical.
