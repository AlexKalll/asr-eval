# Dataset.ET and Leyu versus Sagalee and WAXAL: overlap audit

## Finding

Across the pinned **full labeled source corpora**, the audit found **zero shared Qubee-normalized transcripts and zero identical decoded audio fingerprints** between Dataset.ET, Leyu Benji, Sagalee, and WAXAL Oromo. The prepared Dataset.ET test WAVs were independently checked against their original test-shard rows: all **316/316 IDs, references, and decoded PCM fingerprints match**.

| Full source corpus | Clips checked | Splits included | Shared normalized prompts with another corpus | Cross-corpus exact PCM matches |
| --- | ---: | --- | ---: | ---: |
| Dataset.ET Afaan Oromoo | 3,594 | train, validation, test | 0 | 0 |
| Sagalee | 53,573 | train, dev, test | 0 | 0 |
| WAXAL Oromo ASR | 45,045 | train, validation, test | 0 | 0 |
| Leyu Benji Oromo subset | 386 | train-only | 0 | 0 |

The row counts, split counts, and clip-ID-level match details are in the local Git-ignored `result/oromo-overlap-audit/summary.json`, which is reproducible with the audit script.

## Important finding inside Sagalee

The complete Sagalee source contains **208 repeated decoded-PCM rows** (196 exact-audio groups), but **none of these exact-audio groups cross train/dev/test**. This means the audit did not find exact audio leakage between its official splits; it did find repeated audio within one split that is worth a separate data-quality review. The audit did not remove or alter any source record.

Dataset.ET's metadata also has seven prompts repeated between its validation and test splits, while its train/test prompt overlap is zero. This was found in the earlier dataset metadata audit and is separate from cross-corpus duplication.

## Method and limits

- Pinned and scanned all labeled Parquet shards, not only the scored test clips. Dataset.ET is pinned to `5b6f398c4da98454c4d018501a27f00f365c7de8`, Sagalee to `059d8a295a29b43b17871ef57201beca3b22753f`, and WAXAL to v2.0 commit `735f3682ba251d256dc096645d71fc522b0be51e`.
- Compared reference strings after the repository's Qubee-safe normalizer v1.1.
- Decoded audio, downmixed it to mono, resampled it to 16 kHz with the same high-quality resampler used for preparation, quantized it to PCM-16, and compared SHA-256 hashes.
- The WAXAL current baseline revision (`bc7b22e6177b86aeb9a30f70ebc40b05fcdaf3cf`) has the same 25 labeled Oromo shard LFS hashes as the pinned v2.0 source used here.

The separate [SoundWaveET Leyu Oromo sample repository](https://huggingface.co/datasets/SoundWaveET/leyu-oromo-speech-corpus-2026) contains three recordings but no usable clip-level transcript references. It was not included in the ASR corpus comparison or the exact-match conclusion below.

No exact matches in this check is strong evidence against direct reuse of the same prompts or unchanged/PCM-identical recordings in the four listed full sources. It does **not** prove there are no paraphrased prompts or lossy-transcoded/re-recorded near-duplicates. The report includes no transcript text. Raw data and Parquet source files remain local under Git-ignored `data/audio/`.

## Reproduce

```bash
python scripts/prepare_oromo_corpora.py
python scripts/audit_oromo_corpus_overlap.py --download-sources
```

The external audio is organized under `data/audio/external/{snapwre,leyu}/`. Full pinned source Parquet archives are under `data/audio/source/{dataset-et,sagalee,waxal-orm-v2}/`. Run `python -m pytest -q` for the audit utility tests and the rest of the repository suite.
