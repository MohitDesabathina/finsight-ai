# Local retrieval

Windows x64, Intel Core i5-12500T, Python 3.14.11. verify.bat full builds 3,000 synthetic pages by repeating 12 topics with distinct unit identifiers. Five query types, 10 warmups, 100 serial calls. Nearest-rank p50 16.4849 ms, p95 22.8803 ms, p99 26.8832 ms. Excludes startup, HTTP and generation. The full suite writes `.runtime/perf.json` with `raw_ns` and `percentiles_ms`. This measures duplicated-topic scale. Ranking quality on 12 curated queries over the 13 original pages is recorded separately in `.runtime/scores.json`. No large-corpus accuracy claim.

Run `verify.bat full` after setup on Windows. `test_eval` writes reciprocal rank and recall at five. `test_benchmark` checks that each query returns a hit. The original local `evidence` files are absent from the checkout, so the latency figures above are historical.
