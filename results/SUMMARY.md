# Phase A Summary: Afaan Oromo ASR Baselines



- **Normalizer:** headline = Qubee-safe `v1.1` (`keep_digits=True`, preserves `a-z`, `0-9`, space, and word-internal *hudhaa* `'`); Hudhaa-Blind is reported as an ablation.
- **Test sets:** Sagalee test (1,178 utterances, 2.41 h, read speech, dialect-labeled) and WAXAL `orm_asr` test (3,782 utterances, 18.25 h, spontaneous speech, speaker-disjoint). Both manifests are frozen (`MANIFESTS.sha256`).

## General / Zero-Shot Baselines

| Dataset | Model | n | Hours | Headline WER (%) | Headline CER (%) | Hudhaa-Blind WER (%) | Hudhaa-Blind CER (%) | Source |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| sagalee | `mms` | 1178 | 2.41 | 39.34 | 8.91 | 39.18 | 8.85 | `results/phase_a/sagalee/mms/metrics.json` |
| sagalee | `buzzasr` | 1178 | 2.41 | 56.21 | 16.46 | 56.01 | 16.32 | `results/phase_a/sagalee/buzzasr/metrics.json` |
| waxal | `mms` | 3782 | 18.25 | 32.03 | 7.64 | 31.90 | 7.59 | `results/phase_a/waxal/mms/metrics.json` |
| waxal | `buzzasr` | 3782 | 18.25 | 50.01 | 15.95 | 49.78 | 15.84 | `results/phase_a/waxal/buzzasr/metrics.json` |

## WAXAL-Exposed Models (Trained on WAXAL or Possibly Overlapping)

| Dataset | Model | n | Hours | Headline WER (%) | Headline CER (%) | Hudhaa-Blind WER (%) | Hudhaa-Blind CER (%) | Source |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| sagalee | `ethio_asr` | 1178 | 2.41 | 30.95 | 6.53 | 30.85 | 6.50 | `results/phase_a/sagalee/ethio_asr/metrics.json` |
| sagalee | `sunbird_whisper` | 1178 | 2.41 | 34.82 | 9.02 | 34.68 | 8.95 | `results/phase_a/sagalee/sunbird_whisper/metrics.json` |
| waxal | `sunbird_whisper` | 3782 | 18.25 | 20.83 | 5.44 | 20.76 | 5.42 | `results/phase_a/waxal/sunbird_whisper/metrics.json` |
| waxal | `ethio_asr` | 3782 | 18.25 | 24.38 | 6.09 | 24.30 | 6.07 | `results/phase_a/waxal/ethio_asr/metrics.json` |

## sagalee: Per-Dialect Headline WER / CER (%)

| Dialect | `ethio_asr` | `mms` | `buzzasr` | `sunbird_whisper` |
| :--- | ---: | ---: | ---: | ---: |
| `Arsii-Baale` | 31.76 / 7.63 | 39.53 / 9.08 | 57.57 / 17.57 | 34.92 / 8.41 |
| `Giddugala/Shawaa-Tuulama` | 25.16 / 4.71 | 30.10 / 4.91 | 48.59 / 12.67 | 26.67 / 4.88 |
| `Wallagga-Maccaa` | 32.37 / 6.21 | 42.60 / 10.20 | 57.82 / 16.85 | 37.76 / 11.05 |

## Key Findings

- **Best on read speech (Sagalee):** `ethio_asr` (30.95% WER / 6.53% CER). **Best on WAXAL:** `sunbird_whisper` (20.83% / 5.44%), with `ethio_asr` second (24.38%).
- **Every model is worse on Sagalee than on WAXAL.** Sunbird's gap (+14.0 WER points) is about twice the others (Ethio-ASR +6.6, MMS +7.3, BuzzASR +6.2), which fits possible WAXAL exposure (see caveats).
- **WER is 3 to 5 times CER for every run**, so many word errors are small spelling or word-boundary differences.
- **Hudhaa-blind scoring changes results very little** (WER -0.07 to -0.23 points) and does not change the model ranking.
- **Dialects:** Giddugala/Shawaa-Tuulama is easiest and Wallagga-Maccaa hardest by WER for all four models.
- **BuzzASR is weak but not broken:** output lengths match the references, and repetition loops and wrong-script text are negligible.

## Caveats & Dropped Baseline Note

- **Sunbird Whisper-51 WAXAL Contamination Caveat:** `Sunbird/asr-whisper-51-african-languages` was fine-tuned on African speech corpora that may overlap with WAXAL; its training data has not been verified. Treat its WAXAL score as potentially in-domain and rely on Sagalee for out-of-domain comparison.
- **BuzzASR Training Data:** the training data of `BuzzASR/oromo` has not been checked for overlap with either test set.
- **Dropped Baseline (`openai/whisper-large-v3`):** Whisper has no native `orm` language token. A 10-utterance Sagalee smoke test (from an earlier run; the file is in the pre-rerun backup, not in this run's output) showed wrong-script hallucinations (Arabic, Sinhala, Georgian, Gujarati) and phonetic Latin; literature reports `128.65%` WER on WAXAL Oromo (labeled as literature).