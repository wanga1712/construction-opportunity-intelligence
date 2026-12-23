# WIP-9.4.1 V5 source identity and exact recovery gate

Base: 34cf7687f0992d2ef9b1bbb7e74598e40f2c46c2 (canonical). The 24/24 previously accepted tests concern schema and downloader; not the source resolver.

## Live report (2026-12-23)

Recovery: 11/21 source ID/key pairs match the existing resolver; 10 source IDs exist but key differs; 0 absent. All 8 retained files validated with SHA-256. Restricted manifest on S13: /home/sergey/wip941_v5_recovery_manifest_20261223.json, SHA-256 a4d5a99d5fd280d6a0a1fcf1cb38923f62e54c672ace8b5845aba8767cab5152. Do not load its full contents into the model or publish URLs. These are operator-reported facts, not independently accessed by GitHub.

## Defect and review candidate

Legacy resolver hashes normalized URL only and deduplicates by URL/filename; therefore it may collapse separate source rows before strict DB registration. New opt-in V5 resolver uses versioned SHA-256 of JSON [S13_V5_SOURCE_V1, link-table, native row ID, normalized URL], so distinct source rows and multiple locators on one row survive. URL normalization is reused, filename is metadata, exact repeat within one source identity is collapsed. Legacy resolver remains default. Strict V5 Downloader opts in. No historical keys, paths or IDs changed.

This changes the calculated source key for all V5 acquisitions (including 11 legacy-resolver matches), not only the 10 discrepancies. New key is a source locator identity, not evidence of identical bytes. URL changes can change key; no heuristic automatic aliasing. Old manifests are evidence and must not be used as new V5 allowlists verbatim. No HTTP or supplemental queue authorization.

## Next exact read-only gate

Run only new tests tests.test_stage4_v5_source_identity with the accepted runtime PYTHONPATH, and changed import syntax checks. Use the existing manifest locally, not a new broad DB audit. For each of the 21 recovery source IDs, compare exact old physical key, previous resolver URL hash and current source-row normalized URL/hash, source family/contract, and actual historical source locator or native attachment ID where available. For the ten mismatches classify PROVEN_KEY_FORMAT_CHANGE / PROVEN_LOCATOR_CHANGE / UNRESOLVED using explicit evidence. A 32-character historical key is not by itself proof of native ID; same source ID/name alone is insufficient. Preserve legacy evidence; do not rebind historical rows. Compute V5 keys using the actual reviewed resolver implementation and record old/current/V5 mappings in a new restricted manifest; keep unresolved items blocked. Check distinct V5 keys and complete RAR volume sets per procurement; do not issue HTTP. Retained eight file IDs and their validated hashes stay unchanged; do not re-read bytes if their accepted evidence is unchanged. Return counts per classification and manifest path/hash only. If no proof exists for a locator change, report it rather than infer equivalence.

A supplemental producer, persisted exact source allowlist, claim fence and retained-artifact handoff still require separate implementation and acceptance. No replay of five original tasks, no next 25, no production DDL, no worker restarts.
