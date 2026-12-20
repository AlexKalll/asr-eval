# Benchmark Ethio-ASR Multilingual 600M on the frozen Oromo test sets

- **Base:** `iCog-Labs-Dev/asr-eval:main`
- **Compare:** `AlexKalll/asr-eval:feat/ethio-asr-multilingual-600m` (`4a5d1f3`)

## Summary

- Add the Ethio-ASR Multilingual 600M checkpoint and reproduce the monolingual Ethio-ASR Oromo baseline on the existing Sagalee and WAXAL v2 manifests.
- Add a data preparation command that pins the official test shards and checks their hashes, clip IDs, references, speakers, and durations against the frozen manifests.
- Pin both model revisions and record decoding settings, aggregate scores, and rerun commands in `results/ETHIO_CTC_V2.md`.

## Results

| Checkpoint | Sagalee WER / CER | WAXAL WER / CER |
| --- | ---: | ---: |
| Ethio-ASR Oromo | 30.88% / 6.48% | 24.20% / 5.91% |
| Ethio-ASR Multilingual 600M | 35.73% / 8.55% | 24.44% / 5.81% |

The Oromo-only checkpoint had lower WER on both datasets (4.85 points lower on Sagalee). The WAXAL results were close; both model cards list WAXAL as a training source, and exact test-clip overlap was not independently verified.

## Verification

- Scored all 4,950 frozen clips with each checkpoint and both normalization modes.
- `python -m pytest -q`: 71 passed in the benchmark checkout.
