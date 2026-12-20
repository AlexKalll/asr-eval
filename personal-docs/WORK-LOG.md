# Work log

## 2026-12-20 — First reproducible Oromo benchmark extension

- Starting point: iCog Labs `main` at `9ac704c`. Its best published v2 WER was 30.92% (Ethio-ASR Oromo, Sagalee) and 20.64% (Sunbird Whisper-51, WAXAL).
- Datasets: [Sagalee official test](https://huggingface.co/datasets/turiabu/Sagalee) and [WAXAL Oromo ASR official test](https://huggingface.co/datasets/google/WaxalNLP). Use the repo's existing cleaned v2 clip lists, which keep 1,177 and 3,773 clips respectively. The repo's `v2` describes its own cleanup, not a switch to WAXAL v3.
- First comparison: rerun [Ethio-ASR Oromo](https://huggingface.co/badrex/Ethio-ASR-oromo) as a control, then evaluate [Ethio-ASR Multilingual 600M](https://huggingface.co/badrex/Ethio-ASR-multilingual-600M) on the identical inputs. Both checkpoint cards report training on WAXAL; test-clip overlap is unverified.
- **Completed:** all 4,950 test clips verified; both checkpoints scored on both test sets. The monolingual control got 30.88% / 24.20% WER (Sagalee / WAXAL), versus 35.73% / 24.44% for the multilingual candidate. See [the report and rerun commands](../results/ETHIO_CTC_V2.md). Repository tests: 71 passed.
- **PR handoff:** benchmark re-created from `upstream/main` and published to [`origin/feat/ethio-asr-multilingual-600m`](https://github.com/AlexKalll/asr-eval/tree/feat/ethio-asr-multilingual-600m), commit `4a5d1f3` authored and committed by Kaletsidik Ayalew. Use [the draft PR body](pr-drafts/ETHIO-ASR-MULTILINGUAL-600M.md) when opening the PR manually.
- Next model to investigate: Meta Omnilingual ASR CTC 300M v2. See the [next-run plan](NEXT-EXPERIMENT.md) for source links, the clip-length edge case, and checks before scoring.
- Next dataset: follow up on `feat/snapwre-orm-eval`; ask the team whether they have results before repeating the run. The [Snapwre dataset card](https://huggingface.co/datasets/snapwre/afaan-oromoo-speech) reports 316 official test clips and 30 test speakers. Keep it distinct from conversational speech and audit speaker and prompt overlap.
- Later: add speed and failure metrics, then fine-tune while the ECS is available. Before training, pick a data license and freeze speaker-disjoint train/dev/test sets. Keep the benchmark test audio out of training and tuning.

### Steps followed

1. Checked the dataset cards and selected only the official Sagalee `test` shard and the two WAXAL `orm_asr` `test` shards. Downloaded pinned revisions and compared each file's SHA-256 with the publisher's value.
2. Ran `scripts/prepare_v2_audio.py` with `--local-shards` against those downloads. It checked the frozen v2 hashes, matched IDs, references, speakers, and durations, then wrote 16 kHz mono WAV files. Kept the existing exclusions (one Sagalee, nine WAXAL).
3. Loaded the two pinned Ethio-ASR checkpoints. Used `scripts/run_v2_ethio_ctc.py` with `--model ethio-oromo --device cuda:0` and `--model ethio-multilingual --device cuda:1`. Both used FP32, greedy CTC, and batch size 8. Stripped the multilingual checkpoint's leading language tag before scoring.
4. Checked that each checkpoint predicted exactly one transcript for each test clip and ran both existing normalizers. Compared the resulting WER/CER with the team baseline and published the aggregate [benchmark report](../results/ETHIO_CTC_V2.md), which lists the environment and reproduction commands.
5. Ran `.venv/bin/python -m pytest -q` (71 passed). Pushed the benchmark and this tracker to `origin/mine`. For subsequent commits, verified the author and committer name is Kaletsidik Ayalew and GitHub SSH authenticates as `AlexKalll`.

## 2026-12-20 — Meta Omnilingual ASR CTC 300M v2

1. Started `feat/omnilingual-asr-ctc-300m-v2` from `upstream/main`. Used the hydrated audio from the earlier run and rechecked the frozen manifest hashes and WAV properties before scoring.
2. Downloaded the official CTC checkpoint and written-v2 tokenizer from Meta's asset cards. Recorded their SHA-256 values and configured the runner to load only matching files. Used a separate Python 3.12 environment with `omnilingual-asr==0.2.0`, `fairseq2==0.6.0`, and CUDA 12.8 builds of PyTorch and torchaudio 2.8.0. The first install failed because KenLM needed `Python.h`; installing `python3.12-dev` resolved it. The [benchmark report](https://github.com/AlexKalll/asr-eval/blob/feat/omnilingual-asr-ctc-300m-v2/results/OMNILINGUAL_CTC_300M_V2.md) records the setup and rerun commands.
3. Ran `/tmp/opencode/asr-omni-venv/bin/python -u scripts/run_v2_omnilingual_ctc.py --assets /tmp/opencode --device cuda:0 --smoke --out result/v2-omni-ctc-smoke` from the repository root, with `OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2`. The smoke test decoded eight clips per dataset, including the longest in each. Then removed `--smoke` and changed `--out` to `result/v2-omni-ctc` for the full run.
4. Verified 1,177 Sagalee and 3,773 WAXAL predictions. Split four WAXAL clips longer than 30 seconds and joined their segment transcriptions before scoring. Headline WER/CER: **47.21% / 9.77%** on Sagalee and **40.46% / 9.22%** on WAXAL. Both trail the monolingual Ethio-ASR rerun. Ran `.venv/bin/python -m pytest -q`: 71 passed.
5. Prepared the [Omnilingual PR draft](pr-drafts/OMNILINGUAL-CTC-300M-V2.md) for manual submission. Keep Ethio-ASR Oromo as the control. Next, check whether Snapwre official-test scores are available and decide whether to run a larger language-conditioned checkpoint on the same test sets.
