# Benchmark Meta Omnilingual ASR CTC 300M v2 on Afaan Oromo

- **Base:** `iCog-Labs-Dev/asr-eval:main`
- **Compare:** `AlexKalll/asr-eval:feat/omnilingual-asr-ctc-300m-v2` (`0acc971`)

## Summary

- Add a runner for Meta's official Omnilingual ASR CTC 300M v2 checkpoint and tokenizer, with checksums for both artifacts and for the existing v2 manifests.
- Split clips longer than 30 seconds into near-equal non-overlapping segments and join the predictions before scoring, preserving one prediction per original clip.
- Record installation, smoke test and full-run commands in `results/OMNILINGUAL_CTC_300M_V2.md`.

## Results

| Dataset | Clips | Omnilingual WER / CER | Ethio-ASR Oromo reference WER / CER |
| --- | ---: | ---: | ---: |
| Sagalee v2 | 1,177 | 47.21% / 9.77% | 30.88% / 6.48% |
| WAXAL Oromo v2 | 3,773 | 40.46% / 9.22% | 24.20% / 5.91% |

The 300M CTC variant trailed Ethio-ASR Oromo on both sets; keep the latter as the stronger baseline for now. Training overlap with these test sets was not independently verified for the Omnilingual checkpoint.

## Verification

- Smoke-tested 16 clips, including the longest clip from each dataset.
- Scored all 4,950 frozen clips under both normalizers; checked exact coverage and verified the four segmented WAXAL clips each produced one final transcript.
- `python -m pytest -q`: 71 passed.
