# Ethio-ASR: monolingual vs. multilingual on the frozen v2 test sets

This experiment compares [Ethio-ASR Oromo](https://huggingface.co/badrex/Ethio-ASR-oromo) (the existing baseline) with [Ethio-ASR Multilingual 600M](https://huggingface.co/badrex/Ethio-ASR-multilingual-600M), which recognizes five Ethiopian languages including Oromo. Both model cards report training on WAXAL. The WAXAL scores are in-domain; exact test-clip overlap with checkpoint training was not independently verified.

## Results — 2026-12-20, NVIDIA H200 NVL

| Dataset | Checkpoint | Headline WER / CER | Hudhaa-blind WER / CER |
| --- | --- | ---: | ---: |
| Sagalee | Ethio-ASR Oromo | **30.88% / 6.48%** | 30.78% / 6.46% |
| Sagalee | Ethio-ASR Multilingual 600M | 35.73% / 8.55% | 35.57% / 8.49% |
| WAXAL | Ethio-ASR Oromo | **24.20%** / 5.91% | 24.12% / 5.89% |
| WAXAL | Ethio-ASR Multilingual 600M | 24.44% / **5.81%** | 24.35% / 5.78% |

The monolingual model was better by **4.85 WER points on Sagalee**. On WAXAL the models were close: the monolingual model had 0.24 points lower WER and the multilingual model had 0.10 points lower CER. No uncertainty intervals were computed, so the small WAXAL gaps should not drive selection. The rerun matched the published monolingual WAXAL WER and CER; on Sagalee it was 0.04 WER points and 0.02 CER points lower than the published row in [SUMMARY.md](SUMMARY.md). The rerun used pinned dependencies; the earlier run's exact environment was not recorded here.

## Test sets and scoring

| Official source | Frozen v2 clips | Hours | Excluded by the repo |
| --- | ---: | ---: | ---: |
| [Sagalee `test`](https://huggingface.co/datasets/turiabu/Sagalee/tree/059d8a295a29b43b17871ef57201beca3b22753f) | 1,177 | 2.4083 | 1 |
| [WAXAL `orm_asr` `test`](https://huggingface.co/datasets/google/WaxalNLP/tree/bc7b22e6177b86aeb9a30f70ebc40b05fcdaf3cf/data/ASR/orm) | 3,773 | 18.2243 | 9 |

Both models use the same 16 kHz mono PCM-16 inputs, greedy CTC decoding, FP32, and batch size 8. The multilingual checkpoint can prepend a language tag like `[ORM]`; only a leading supported-language tag is stripped before the shared Qubee v1.1 normalizer. Lower WER and CER are better.

The pinned model revisions were `9b1074af92478ee9146fb46bc9296a36b4ea6f77` (Oromo) and `5a099192a8a56f118d3515f70f5f44428fd29730` (multilingual). Both models scored all 4,950 clips under both scoring rules.

## Reproduce

From the repo root in a Python 3.12 environment, install a CUDA build of PyTorch 2.8.0 (CUDA 12.8 in this run) and the other packages. The relevant version pins for this run were Transformers 4.57.3, Hugging Face Hub 0.36.0, PyArrow 22.0.0, librosa 0.11.0, SoundFile 0.14.0, and jiwer 4.0.0.

```bash
export HF_HUB_DISABLE_XET=1 HF_HUB_DOWNLOAD_TIMEOUT=120
python scripts/prepare_v2_audio.py
python scripts/run_v2_ethio_ctc.py --model ethio-oromo --device cuda:0
python scripts/run_v2_ethio_ctc.py --model ethio-multilingual --device cuda:0
```

`prepare_v2_audio.py` pins the source revisions and verifies shard and manifest checksums plus clip IDs, references, speakers, and durations. If you already have the official Parquet files, pass `--local-shards DIR` with the original filenames. The runner pins both model revisions, checks that predictions exactly cover each frozen manifest, and writes configuration and aggregate metrics under `result/v2-ethio-ctc/`. It also writes utterance-level predictions and detailed reports locally; those contain reference transcripts and should stay out of PRs.
