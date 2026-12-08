# WIP-34.S3.4 safe aggregate status

- Fixed cohort size: 484 S7 procurement records for 2026-12-03; source identities are intentionally omitted here.
- Protected S13 archive was built with an embedded SHA-256 manifest and locally verified. It includes 484 source rows, 336 saved Qwen inference runs, 304 saved inference attempts, saved diagnostics, and 10 unique current Gonka pilot records. No credentials are included.
- Provenance limit: historical Qwen prompt text is not stored in the inference runs. Prompt hashes and raw/validated model outputs are available where recorded. Canonical cards, model inputs, and current prompt text are reconstructed from current code and are explicitly marked as reconstructed, not historical snapshots.
- Exact target `deepseek-ai/DeepSeek-V4-Flash-0731` was listed by authenticated `/models` and `/v1/models` requests (HTTP 200; three models listed). A short control request and one real V3 prompt also returned HTTP 200.
- The 10-record V3 pilot produced 5 validated/routed results and 5 HTTP 503 `provider_unavailable` overload errors. Successful request times were 9.881–65.542 seconds; failed requests returned after 91.097–91.283 seconds. This does not meet the stability requirement for full replay. Error records have provider request IDs and bodies; the pilot client did not retain response headers on failures, so `Retry-After` is unavailable for those errors. No upstream node identity was exposed.
- A separate `Unsupported tool type: namespace` error is a request-format incompatibility for a client sending that tool type; the replay sends no tools, so it is distinct from the observed 503 overloads and does not indicate a bad API key or base URL.
- No alternate approved Gonka gateway with existing credentials was present in the S13 project configuration. No full Gonka replay, production write, deployment, or timer change was performed.
- Sensitive source rows, prompts, and model responses are not published in this public repository.
