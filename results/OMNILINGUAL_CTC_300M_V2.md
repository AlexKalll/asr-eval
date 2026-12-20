# Meta Omnilingual ASR CTC 300M v2 — Afaan Oromo benchmark

## Results — 2026-12-20

| Dataset | Headline WER / CER | Hudhaa-blind WER / CER | Ethio-ASR Oromo reference WER / CER |
| --- | ---: | ---: | ---: |
| Sagalee v2 | 47.21% / 9.77% | 46.96% / 9.67% | 30.88% / 6.48% |
| WAXAL Oromo v2 | 40.46% / 9.22% | 40.29% / 9.15% | 24.20% / 5.91% |

Lower is better. The small Omnilingual CTC checkpoint had **16.33 points higher WER on Sagalee** and **16.26 points higher WER on WAXAL** than the monolingual Ethio-ASR [rerun](https://github.com/AlexKalll/asr-eval/blob/feat/ethio-asr-multilingual-600m/results/ETHIO_CTC_V2.md), and higher WER than [the published MMS-1B baseline](SUMMARY.md) on both sets. This result is for the 300M CTC checkpoint and does not rank larger or language-conditioned variants. Ten Sagalee predictions were empty after normalization; they were kept in scoring. No WAXAL predictions normalized to empty.

## Setup

This run used [Meta's `omniASR_CTC_300M_v2`](https://github.com/facebookresearch/omnilingual-asr#model-architectures) and its reference implementation on one NVIDIA H200 NVL, using FP32 greedy CTC and batch size 8 with no language prompt. The runner checks the SHA-256 of the official checkpoint and written-v2 tokenizer before loading either. Meta documents [`facebook/omnilingual-asr-corpus`](https://huggingface.co/datasets/facebook/omnilingual-asr-corpus) as a training source for the model family; training overlap with Sagalee or WAXAL was not independently verified for this checkpoint.

We reused the repo's frozen Sagalee v2 (1,177 clips, 2.4083 h) and WAXAL Oromo ASR v2 (3,773 clips, 18.2243 h) manifests and the existing Qubee v1.1 scoring rules. The runner checks manifest hashes, audio rate, mono channel and duration, and one prediction per original clip. Four WAXAL clips exceeded the 30-second segmentation threshold. Each was split into two near-equal non-overlapping parts, transcribed in order, and scored as a single utterance against the original reference. No clips were dropped. Sagalee needed no segmentation.

The 16-clip smoke run included the longest clip from each dataset and exercised segmentation on a 43.656-second WAXAL clip. The full run scored all 4,950 clips under both normalizers. The repository suite passed all 71 tests.

## Reproduce

Use Python 3.12 and `uv` on Linux with CUDA 12.8 wheels. Install `python3.12-dev` (for building KenLM), a C++ compiler, CMake and libsndfile if your system does not already have them.

```bash
uv venv .venv-omni --python python3.12
uv pip install --python .venv-omni/bin/python \
  --extra-index-url https://fair.pkg.atmeta.com/fairseq2/whl/pt2.8.0/cu128 \
  --extra-index-url https://download.pytorch.org/whl/cu128 \
  --index-strategy unsafe-best-match \
  'torch @ https://download-r2.pytorch.org/whl/cu128/torch-2.8.0%2Bcu128-cp312-cp312-manylinux_2_28_x86_64.whl' \
  'torchaudio==2.8.0+cu128' 'fairseq2==0.6.0' 'omnilingual-asr==0.2.0' \
  'jiwer==4.0.0' 'soundfile==0.14.0' 'pyarrow==22.0.0'

mkdir -p result/omni-assets
curl -fL 'https://dl.fbaipublicfiles.com/mms/omniASR-CTC-300M-v2.pt?download=1' -o result/omni-assets/omniASR-CTC-300M-v2.pt
curl -fL https://dl.fbaipublicfiles.com/mms/omniASR_tokenizer_written_v2.model -o result/omni-assets/omniASR_tokenizer_written_v2.model

export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
.venv-omni/bin/python scripts/run_v2_omnilingual_ctc.py --assets result/omni-assets --smoke --out result/omni-smoke
.venv-omni/bin/python scripts/run_v2_omnilingual_ctc.py --assets result/omni-assets --out result/omni-full
```

These commands expect the already-hydrated `data/audio/` from the frozen v2 test sets. On a new machine, the [Ethio-ASR benchmark branch](https://github.com/AlexKalll/asr-eval/tree/feat/ethio-asr-multilingual-600m) has `scripts/prepare_v2_audio.py` and instructions for hydrating the exact pinned shards. If that checkout has the WAV files, pass `--audio-root path/to/that/checkout` to the runner here. Each run needs a fresh output directory. Per-clip outputs contain reference transcripts and should stay local under the ignored `result/` directory.
