# Audit Dataset.ET and Leyu against Sagalee and WAXAL Oromo

- **Base:** `iCog-Labs-Dev/asr-eval:main`
- **Compare:** `AlexKalll/asr-eval:feat/oromo-dataset-et-leyu-eval` (`c7049be`)

## Summary

- Organize local data under `data/audio/` while keeping raw audio and source Parquet files Git-ignored.
- Add a reproducible full-source audit comparing Qubee-normalized references and decoded 16 kHz mono PCM-16 fingerprints.
- Document source revisions, split counts, test-set alignment, and caveats in `results/DATASET_OVERLAP_AUDIT.md`.

## Findings

- Scanned 3,594 Dataset.ET, 53,573 Sagalee, 45,045 WAXAL Oromo, and 386 Leyu Benji labeled source rows.
- Found zero shared normalized prompts and zero exact decoded PCM matches across the four sources.
- Verified the prepared Dataset.ET test set matches its full source on all 316 IDs, references, and PCM fingerprints.
- Sagalee has 208 repeated decoded-audio rows internally, but no exact-audio group crosses train/dev/test. The audit does not remove these rows.
- The three-recording SoundWaveET Leyu sample listing lacks usable clip-level references and is not included as an ASR benchmark.

## Verification

- `python -m pytest -q`: 73 passed.
- Raw audio and detailed ID-level audit output are local under Git-ignored `data/audio/` and `result/`.
- Exact PCM and normalized-text checks do not assess paraphrased prompts or lossy-transcoded/re-recorded near-duplicates.
