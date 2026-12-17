# WIP-9.3 factual feeder discovery scope

Production overlay patch for the installed CRM runtime; the canonical source module is an older, non-identical implementation and must not replace the installed module wholesale.

- Original production base SHA-256: ece4a4c80c625b5d379400c3e48f8ddca19c8309b69e22c570465c93d5c9ba63
- Patched production SHA-256: 25766b93cdf8d8289935d1958b52f6d6cbfa5574734b61cdebadb1d280cc4cb5
- Backup: /opt/CRM_Streamlit/backups/wip93_20261217_094500/factual_feeder.py
- Patch: deploy/s13/patches/WIP-9.3-factual-feeder-discovery-scope.patch

The discovery ID allowlist restricts only rows that lack a current category opportunity (the discovery lane). Normal current-opportunity candidates retain the existing commercial, admission, lifecycle and document-link gates. Invalid non-empty allowlists fail closed. The feeder logs how many otherwise eligible discovery rows remain held by the canary, separately from commercial exclusions. Queue admission remains bounded by the existing batch/watermark settings.
