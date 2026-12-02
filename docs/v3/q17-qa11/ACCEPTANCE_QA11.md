# Q17 QA11 technical acceptance / QA12 boundary

Accepted only the Android instrumentation contour for metadata readback and explicit Q13 association projection.

- QA11 exact tested commit: 6a30d6dd94b5a1cd26ebc38d61c1c73472e96e24
- GitHub Actions: 46974876885, all four jobs completed successfully.
- Independent verification of original artifact bytes: SHA-256, ZIP CRC, exact API/commit, exact 12 XML identities per API, zero failures/errors/skips, identical 268-file manifest.
- Canonical SHA-256 of the identical manifest (sorted keys, compact UTF-8 JSON): 6eab0fc3b70171332e1bbb6cf81da253bb0ba321c2fc0d0a94463a452f6e45eb
- API31: a5bdd0edb71b887fe34f708a70bf5558d0103e52c6c1009c731306dc8de986af
- API34: f336748d69d4d3e8b522219bab11f1e2510abc3a39ed97cb8d74d6f8b085a04f
- API35: dba349e8193286438debefa9f69a2fc0610ee7747d304817f7e6f279caad9840
- API36: 3485e91a29607431cc4b84d44223cd70aa08f608c421e5a5ce614ed1fdb92a4b

48/48 exact Android tests. QA11 does not implement process-death persistence of an actual Q07 queue reservation; helper reopen is not actual Android process death. No actual Q17 app route or Q13 analytical consumer. No activation or production use.

QA12 candidate: eight additional Android WebView tests; read-only synthetic diagnostic renderer, no browser write/acknowledge method, no IDs or medical payload exposed, no network or DOM storage. It is not the approved Q17 layout. No production asset, manifest, writer grant, dose/timing logic or database migration is changed. A separate native queue lifecycle design must resolve explicit cancellation and unknown outcome without automatic replay before connecting the production Q07/Q17 workflow. 
