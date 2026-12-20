# Afaan Oromo ASR on Dataset.ET and Leyu

## Results — 2026-12-20

| Checkpoint | Dataset.ET official test (WER / CER) | Leyu Benji Oromo shard (WER / CER) |
| --- | ---: | ---: |
| Ethio-ASR Oromo | **55.20%** / 18.98% | **30.16% / 6.83%** |
| Ethio-ASR Multilingual 600M | 57.07% / 20.43% | 31.50% / 7.12% |
| Meta Omnilingual CTC 300M v2 | 63.82% / **17.35%** | 43.22% / 9.41% |

The Oromo-only checkpoint had the lowest WER on both sources. On Dataset.ET, the Meta checkpoint had the lowest CER but the highest WER of the three. With the hudhaa-blind normalizer, the respective WER/CER pairs were 55.15/18.89, 57.00/20.32, and 63.69/17.19 on Dataset.ET; 30.11/6.82, 31.47/7.11, and 43.12/9.37 on Leyu (all percentages). Neither run establishes that the evaluated clips were unseen during original checkpoint training.

## Dataset checks

- [Dataset.ET Afaan Oromoo v0.1.0](https://huggingface.co/datasets/snapwre/afaan-oromoo-speech/tree/5b6f398c4da98454c4d018501a27f00f365c7de8), CC BY 4.0: scored the official test set, **316 clips, 30 speakers, 0.8529 hours**. Compared all three split memberships using the publisher's metadata. Speaker overlap was zero across all pairs, and the training split shared zero exact or normalized prompts with test. **Seven distinct prompts** occur in both validation and test, both before and after Qubee normalization, contrary to the card's prompt-disjoint claim. WER/CER use the full official test split without tuning on validation. This is read speech from a demographically skewed collection, not a representative conversational test.
- [Leyu Benji Oromo shard](https://huggingface.co/datasets/LeyuCompetition/benji-ethiopian-languages-speech-dataset/tree/2ad2b09430edff446156fd5ad227251a632c6a16), CC BY 4.0: scored **386 clips, 3 speakers, 2.6929 decoded hours**. The dataset publishes a `train` split only. This is an exploratory external check on those recordings, not a held-out Leyu benchmark. The other Oromo-only [SoundWaveET Leyu release](https://huggingface.co/datasets/SoundWaveET/leyu-oromo-speech-corpus-2026) contains just three recordings. Benji's transcripts are prompts read aloud, and only three voices are represented.

`feat/snapwre-orm-eval` already contains a team evaluation workflow. This run uses the official test shard and the three pinned checkpoints from our previous comparisons, and records the measured scores here.

## Reproduce

Use Python 3.12. For data preparation and Ethio-ASR, use the [Ethio-ASR environment](https://github.com/AlexKalll/asr-eval/blob/feat/ethio-asr-multilingual-600m/results/ETHIO_CTC_V2.md) (including PyArrow and Hugging Face Hub). For Meta, use the [Omnilingual environment and verified assets](https://github.com/AlexKalll/asr-eval/blob/feat/omnilingual-asr-ctc-300m-v2/results/OMNILINGUAL_CTC_300M_V2.md). Leyu M4A decoding used FFmpeg 7.0.2. The prepare script can download pinned files or use the published basenames from `--local DIR` and checks their SHA-256 digests either way.

```bash
export HF_HUB_DISABLE_XET=1 HF_HUB_DOWNLOAD_TIMEOUT=120
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
.venv/bin/python scripts/prepare_oromo_corpora.py --ffmpeg ffmpeg
.venv/bin/python scripts/run_oromo_corpora.py --model ethio-oromo --device cuda:0
.venv/bin/python scripts/run_oromo_corpora.py --model ethio-multilingual --device cuda:1
.venv-omni/bin/python scripts/run_oromo_corpora.py --model omni-ctc-300m-v2 --device cuda:2 --assets result/omni-assets
```

Use `cuda:0` for all commands if you have one GPU. The runner uses FP32 greedy CTC and batches of eight segments. All models use the same 16 kHz mono input and segmentation policy: split clips over 30 seconds into equal-length parts (within one sample), then concatenate the segment predictions into one transcript per source clip. This affected 104 Leyu clips and no Dataset.ET clips. Headline scores use the same Qubee v1.1 normalizer as the prior experiments. Audio, manifests, transcripts, and per-clip diagnostics stay under the Git-ignored `result/` directory. The two manifest hashes, counts, and overlap values are emitted by the preparation script to `audit.json`.

Verification: all three checkpoints produced 702 predictions each. A second full run matched all six aggregate JSON files. Repository tests: `python -m pytest -q`, 71 passed.
