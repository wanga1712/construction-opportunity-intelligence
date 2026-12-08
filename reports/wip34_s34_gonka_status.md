# WIP-34.S3.4 safe aggregate status

- Fixed cohort size: 484 S7 procurement records for 2026-12-03; source identities are intentionally omitted here.
- Protected S13 archive was built with an embedded SHA-256 manifest and locally verified. It includes 484 source rows, 336 saved Qwen inference runs, 304 saved inference attempts, and stored diagnostics; no credentials are included.
- Provenance limit: historical Qwen prompt text is not stored in the inference runs. Prompt hashes and raw/validated model outputs are available where recorded. Canonical cards, model inputs, and current prompt text are reconstructed from current code and are explicitly marked as reconstructed, not historical snapshots.
- Gonka diagnostics: the exact configured DeepSeek model was listed by both `/models` and `/v1/models` (HTTP 200); a short control request and one real V3 prompt also returned HTTP 200. This is a point-in-time route check, not a 10-record pilot or proof of sustained capacity. Earlier requests returned provider-unavailable 503 responses; those records lack captured `Retry-After` headers, so upstream attribution and backoff cannot be reconstructed for them.
- No full Gonka replay, production write, deployment, or timer change was performed.
- Sensitive source rows, prompts, and model responses are not published in this public repository.
