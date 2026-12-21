# Local ASR data layout

Raw audio and downloaded Parquet shards live here and are intentionally excluded from Git by `.gitignore`. Manifests and audit summaries describe their provenance; do not commit raw speech in benchmark PRs.

```text
data/
  manifests/                         # tracked Phase A baseline/test manifests
  audio/
    sagalee/                         # Phase A v2 Sagalee model-input WAVs
    waxal/                           # Phase A v2 WAXAL Oromo model-input WAVs
    external/
      snapwre/{audio,manifest.jsonl,audit.json}
      leyu/{audio,manifest.jsonl,audit.json}
    source/
      dataset-et/                     # pinned full train/validation/test Parquet
      sagalee/                       # pinned full train/dev/test Parquet, overlap audit
      waxal-orm-v2/                  # pinned full labeled Oromo source Parquet splits
```

External evaluation audio is 16 kHz mono PCM-16. The JSONL manifests store relative audio paths. Run `python scripts/prepare_oromo_corpora.py` to recreate the two external evaluation folders from their pinned Hub revisions. The three score runs read these files directly via `scripts/run_oromo_corpora.py`.

The full local source Parquet archives used for overlap checks are pinned to Dataset.ET `5b6f398c4da98454c4d018501a27f00f365c7de8`, Sagalee `059d8a295a29b43b17871ef57201beca3b22753f`, and WAXAL `735f3682ba251d256dc096645d71fc522b0be51e` (v2.0). Hub LFS metadata shows the same 25 labeled Oromo shard hashes for WAXAL's current baseline revision `bc7b22e6177b86aeb9a30f70ebc40b05fcdaf3cf`, so a second local copy is not needed. To recreate the full source archives and run the audit, use `python scripts/audit_oromo_corpus_overlap.py --download-sources`. The audit compares every labeled source row with Leyu using normalized transcript equality and decoded, mono 16 kHz PCM-16 fingerprints, and separately checks the prepared Dataset.ET test audio against its full-source test split. The report contains corpus/overlap counts and clip IDs, not transcript text.
