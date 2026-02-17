# Page retrieval
FastAPI GET /search?q=...&ask=false accepts 1–200 characters. GET /page/{id} returns the source record. The React client discards stale responses. Documents are local JSON, never arbitrary URLs. The one external hyperlink is part of the curated input.

BM25 over page text is fused with LanceDB top-40 vector matches using reciprocal ranks. A local signed hashing embedding of 384 dimensions canonicalizes domain synonyms. Coverage and phrase matching rerank candidates. Hash collisions and small synonym vocabulary limit recall. Model mode only accepts a verbatim line with matching question concepts in context. This reduces invention but cannot ensure semantic correctness. Pipe-delimited tables only.

A new index is visible only after row-count verification and atomic pointer replacement. Writers use distinct immutable table names. Old generations remain for inspection. For damaged data, preserve the existing folder and rebuild from the source ZIP in a fresh location. Recheck the content digest and never reuse a corrupted cache. No power-loss guarantee.
