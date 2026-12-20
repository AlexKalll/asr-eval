# Work log

## 2026-12-20 — First reproducible Oromo benchmark extension

- Starting point: iCog Labs `main` at `9ac704c`. Its best published v2 WER was 30.92% (Ethio-ASR Oromo, Sagalee) and 20.64% (Sunbird Whisper-51, WAXAL).
- Datasets: [Sagalee official test](https://huggingface.co/datasets/turiabu/Sagalee) and [WAXAL Oromo ASR official test](https://huggingface.co/datasets/google/WaxalNLP). Use the repo's existing cleaned v2 clip lists, which keep 1,177 and 3,773 clips respectively. The repo's `v2` describes its own cleanup, not a switch to WAXAL v3.
- First comparison: rerun [Ethio-ASR Oromo](https://huggingface.co/badrex/Ethio-ASR-oromo) as a control, then evaluate [Ethio-ASR Multilingual 600M](https://huggingface.co/badrex/Ethio-ASR-multilingual-600M) on the identical inputs. Both checkpoint cards report training on WAXAL; test-clip overlap is unverified.
- **Completed:** all 4,950 test clips verified; both checkpoints scored on both test sets. The monolingual control got 30.88% / 24.20% WER (Sagalee / WAXAL), versus 35.73% / 24.44% for the multilingual candidate. See [the report and rerun commands](../results/ETHIO_CTC_V2.md). Repository tests: 71 passed.
- **PR handoff:** benchmark commit `2026064` contains the reusable code, tests, and aggregate report. Local branch `feat/v2-ethio-ctc-benchmark` points to it. From another machine, fetch `origin/mine`, create a branch from `upstream/main`, and cherry-pick `2026064` to prepare a PR for iCog Labs.
- Next model to investigate: Meta Omnilingual ASR CTC 300M v2. See the [next-run plan](NEXT-EXPERIMENT.md) for source links, the clip-length edge case, and checks before scoring.
- Next dataset: follow up on `feat/snapwre-orm-eval`; ask the team whether they have results before repeating the run. The [Snapwre dataset card](https://huggingface.co/datasets/snapwre/afaan-oromoo-speech) reports 316 official test clips and 30 test speakers. Keep it distinct from conversational speech and audit speaker and prompt overlap.
- Later: add speed and failure metrics, then fine-tune while the ECS is available. Before training, pick a data license and freeze speaker-disjoint train/dev/test sets. Keep the benchmark test audio out of training and tuning.

### Steps followed

1. Checked the dataset cards and selected only the official Sagalee `test` shard and the two WAXAL `orm_asr` `test` shards. Downloaded pinned revisions and compared each file's SHA-256 with the publisher's value.
2. Ran `scripts/prepare_v2_audio.py` with `--local-shards` against those downloads. It checked the frozen v2 hashes, matched IDs, references, speakers, and durations, then wrote 16 kHz mono WAV files. Kept the existing exclusions (one Sagalee, nine WAXAL).
3. Loaded the two pinned Ethio-ASR checkpoints. Used `scripts/run_v2_ethio_ctc.py` with `--model ethio-oromo --device cuda:0` and `--model ethio-multilingual --device cuda:1`. Both used FP32, greedy CTC, and batch size 8. Stripped the multilingual checkpoint's leading language tag before scoring.
4. Checked that each checkpoint predicted exactly one transcript for each test clip and ran both existing normalizers. Compared the resulting WER/CER with the team baseline and published the aggregate [benchmark report](../results/ETHIO_CTC_V2.md), which lists the environment and reproduction commands.
5. Ran `.venv/bin/python -m pytest -q` (71 passed). Pushed the benchmark and this tracker to `origin/mine`. For subsequent commits, verified the author and committer name is Kaletsidik Ayalew and GitHub SSH authenticates as `AlexKalll`.
