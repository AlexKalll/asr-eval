# asr-eval: Afaan Oromo ASR Evaluation Harness

A reproducible way to measure Afaan Oromo speech recognition. It runs ASR models on frozen test sets and scores them with a Qubee-safe text normalizer, so every model is judged by the same rules.

Part of Mahder AI's Quarter 2 work (Phase A: evaluation harness and zero-shot baselines). Current results are in [`results/phase_a/SUMMARY.md`](results/phase_a/SUMMARY.md).

## What it does

```
test manifest -> audio loader -> model adapter -> predictions.jsonl -> normalizer -> WER / CER / slices -> metrics.json + report.md
```

- **Any model plugs in at one step.** A model is a small adapter class. Scoring only reads a `predictions.jsonl` file, so it works on output from any source and needs no GPU.
- **Qubee-safe scoring.** The normalizer keeps `a-z`, digits, spaces and the word-internal hudhaa (`'`), and does not collapse doubled vowels or consonants, because they change meaning in Afaan Oromo.
- **Reports** WER, CER, substitution / deletion / insertion rates, per-dialect and per-condition slices, and the 15 worst utterances.
- **Frozen test sets.** Manifests are checked against `results/phase_a/MANIFESTS.sha256` before inference.

## Test sets

| | Sagalee (`test`) | WAXAL (`orm_asr`, `test`) |
| :--- | :--- | :--- |
| Source | `turiabu/Sagalee` | `google/WaxalNLP` |
| Style | Scripted read speech, 3 dialects | Spontaneous speech, speaker-disjoint |
| Size | 1,178 utterances, 2.41 h | 3,782 utterances, 18.25 h |
| License | CC BY-NC 4.0 (research only) | CC-BY-SA-4.0 |

Prediction files contain Sagalee text. Keep them out of public repositories and demos.

## Models

Registered in `MODEL_REGISTRY` (`src/models/__init__.py`):

| Folder name | Hugging Face model | Group |
| :--- | :--- | :--- |
| `ethio_asr` | `badrex/Ethio-ASR-oromo` | WAXAL-trained |
| `mms` | `facebook/mms-1b-all` (`orm` adapter) | general |
| `buzzasr` | `BuzzASR/oromo` | general |
| `sunbird_whisper` | `Sunbird/asr-whisper-51-african-languages` | WAXAL-exposed (unverified) |

`openai/whisper-large-v3` was dropped: it has no `orm` language token. See the summary for details.

## Repository layout

```
scripts/
  build_manifest.py        build and validate a test manifest
  run_baseline.py          run one model on one manifest -> predictions.jsonl
  run_pipeline.py          one command: infer -> score -> summarize
  compare_normalizers.py   headline vs hudhaa-blind comparison
src/
  data/                    manifest helpers (SHA-256, validation)
  eval/
    normalizer.py          Qubee-safe normalizer (v1.1) and hudhaa-blind variant
    eval.py                scoring harness
  models/                  adapters: base, ethio_asr, mms, buzzasr, sunbird_whisper
tests/                     pytest suite
data/manifests/            frozen test manifests (audio under data/audio/)
results/phase_a/           predictions, metrics, reports, SUMMARY.md
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Inference needs a GPU (developed on a 2-GPU JupyterHub node). Scoring runs on CPU.

Models download from Hugging Face on first use and are cached afterwards. If your environment resets between sessions, set `HF_HOME` to a persistent folder so models are not downloaded again.

## Run everything (one command)

On the GPU machine:

```bash
python scripts/run_pipeline.py --fresh
```

This backs up any existing `results/phase_a` to `results/phase_a_prev_<timestamp>/`, runs every model on both test sets (one job per GPU), scores each run with both normalizers, and writes `NORMALIZER_EFFECT.md` and `SUMMARY.md`.

Useful options:

| Option | Meaning |
| :--- | :--- |
| `--stages infer,score,summarize` | Run only some stages (default: all) |
| `--models ...` / `--datasets ...` | Limit to some models or test sets |
| `--devices cuda:0 cuda:1` | GPUs to use, one job each at a time |
| `--batch-size 8` | Inference batch size |
| `--normalizers headline hudhaa_blind` | Which normalizers to score with (default: both) |
| `--force` | Redo inference even if predictions are complete |
| `--fresh` | Back up results and rerun from scratch |

Without `--fresh`, jobs whose predictions already match the manifest are skipped, so an interrupted run can be resumed.

On a CPU-only machine, after copying `results/phase_a/` over:

```bash
python scripts/run_pipeline.py --stages score,summarize
```

## Run one piece at a time

```bash
# Inference: one model, one test set
python scripts/run_baseline.py --model <name> \
  --manifest data/manifests/sagalee_test_manifest.jsonl \
  --out results/phase_a/sagalee/<folder>/predictions.jsonl \
  --batch-size 8 --device cuda:0

# Scoring: any predictions file
python src/eval/eval.py --preds path/to/predictions.jsonl --out path/to/output_dir \
  [--normalizer headline|hudhaa_blind] [--drop-digits]
```

Model names for `--model` come from `MODEL_REGISTRY`; run `python scripts/run_baseline.py --help` to list them.

## Predictions format

One JSON object per line. Required keys: `id` (unique), `reference`, `hypothesis` (all strings). Optional: `duration_sec`, `dialect`, `condition`, plus any extra fields (`audio_path`, `source`).

```json
{"id": "sagalee_SPKR040_001", "reference": "Qulqulluu amantaa Kiristaanaa ni ibsa.", "hypothesis": "qulqulluu amantaa kiristaanaa ni ibsa", "dialect": "Giddugala/Shawaa-Tuulama", "condition": "read_speech", "duration_sec": 3.46}
```

Any model's output in this format can be scored with `eval.py`.

## Outputs

For each `results/phase_a/<dataset>/<model>/`:

- `predictions.jsonl`: model output
- `metrics.json` and `report.md`: headline scores (Qubee-safe normalizer)
- `norm_hudhaa_blind/`: the same files under the hudhaa-blind normalizer
- `infer.log`: inference log

Top level: `SUMMARY.md` (results) and `NORMALIZER_EFFECT.md` (effect of the normalizer choice).

## Add a new model

1. Add an adapter in `src/models/` that subclasses `BaseASRAdapter` and implements `transcribe(batch_audio) -> list[str]`. Input is a list of 16 kHz mono float32 arrays.
2. Add it to `MODEL_REGISTRY` in `src/models/__init__.py`, following the existing entries, with its group (`general` or `supervised_waxal`).
3. Run `python scripts/run_pipeline.py --models <name>`.

## Tests

```bash
pytest tests/ -v
```

## Notes

- `SUMMARY.md` is generated by `run_pipeline.py`; edits by hand are overwritten on the next run.
- Do not change the normalizer without bumping its version: scores are only comparable under the same normalizer version.