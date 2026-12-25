# Afaan Oromo datasets: current inventory and fine-tuning guidance

**Checked:** 2026-12-21. Local paths in this note are relative to `/root/Research/asr-eval/`.

## 0. What is downloaded, and where

There are **9 named Oromo audio source collections** downloaded locally. Prepared test WAVs are copies/subsets of some of these—not extra datasets. Afrivoice's labeled split counts exactly match WAXAL v2.0, so it is not yet safe to count it as independent labeled volume.

| # | Dataset and kind | Source and published size | Local location |
| --- | --- | --- | --- |
| 1 | **WAXAL Oromo ASR v2.0** — image-prompted/natural speech with transcripts | [Google WAXAL](https://huggingface.co/datasets/google/WaxalNLP), `orm_asr`; 45,045 labeled rows: 38,185 train, 3,078 validation, 3,782 test | Full pinned Parquet: `data/audio/source/waxal-orm-v2/`; prepared 3,773-clip test WAV copy: `data/audio/waxal/` |
| 2 | **Sagalee** — multi-speaker read-speech ASR | [OpenSLR SLR157](https://openslr.org/157/) / [Hugging Face](https://huggingface.co/datasets/turiabu/Sagalee); 53,573 rows, 100 hours, 283 speakers | Full pinned Parquet: `data/audio/source/sagalee/`; prepared 1,177-clip test WAV copy: `data/audio/sagalee/` |
| 3 | **Dataset.ET Afaan Oromoo Speech** — community-recorded read-speech ASR | [Dataset.ET](https://dataset.et/dataset/afaan-oromoo-speech-v0-1-0) / [Hugging Face](https://huggingface.co/datasets/snapwre/afaan-oromoo-speech); 3,594 clips, 9.8 hours, 74 speakers/contributors | Full source: `data/audio/source/dataset-et/`; prepared 316-clip test copy: `data/audio/external/snapwre/audio/` |
| 4 | **Leyu Benji Oromo** — small exploratory ASR set | [Hugging Face](https://huggingface.co/datasets/LeyuCompetition/benji-ethiopian-languages-speech-dataset); 386 clips, 3 speakers, train-only | Prepared WAVs: `data/audio/external/leyu/audio/` |
| 5 | **Open Bible Oromo** — verse-aligned read speech/text | [AfriSpeech Open Bible](https://huggingface.co/datasets/AfriSpeech/open-bible-speech-african); 28,892 train and 1,521 test rows, about 98 hours total | `data/audio/source/afrispeech-open-bible-oromo/`; 35 Parquet shards, about 27.7 GB |
| 6 | **FLEURS Oromo (`om_et`)** — parallel/read-speech ASR | [Google FLEURS](https://huggingface.co/datasets/google/fleurs); 1,701 train, 19 validation, 41 test | `data/audio/source/fleurs-om-et/`; 3 Parquet shards, about 1.57 GB |
| 7 | **Mendeley 17-hour Oromo TTS corpus** — one male reader, paired audio/text | [Mendeley original](https://data.mendeley.com/datasets/mpy85ns82z/1) / [Hugging Face mirror](https://huggingface.co/datasets/b1n1yam/afaan-oromo-tts); 8,076 clips, about 17 hours | `data/audio/source/mendeley-oromo-tts/`; 9 Parquet shards, about 2.7 GB |
| 8 | **Mendeley 3-hour Oromo TTS corpus** — WAVs and text sidecars, no official split | [Mendeley original](https://data.mendeley.com/datasets/hnvkvj589y/1); 1,224 clips, 3 h 11 min, CC-BY-4.0 | `data/audio/source/mendeley-oromo-tts-3h/`; ZIP plus extracted `wavs/`, `text/`, `metadata.csv`; about 2.7 GB |
| 9 | **Afrivoice Ethiopia Oromo** — scripted, unscripted, and Expert audio with manifests | [Digital Umuganda Afrivoice](https://huggingface.co/datasets/DigitalUmuganda/Afrivoice_Ethiopia); authenticated Oromo subset: 118,243 manifest rows (~604 h); 45,045 labeled rows (~222 h) | `data/audio/source/afrivoice-ethiopia-om/om/`; selected Hub files, about 33 GB; audio tarballs/manifests only |

The source folders are pinned and include local `SOURCE.md` provenance notes. Everything under `data/audio/` is Git-ignored; no audio files were pushed. Formats include Parquet, JSONL manifests with compressed tar audio, and ZIP/WAV/text files.

### Not downloaded / not extra datasets

- [OpenSLR Sagalee](https://openslr.org/157/) and Dataset.ET are already present as full pinned sources; their links do not add new audio here.
- Afrivoice was downloaded using the user's fine-grained read token; the token was not copied into Git. Its labeled split counts exactly match WAXAL v2.0 (38,185 / 3,078 / 3,782). This is a strong duplication warning, not an exact text/audio hash audit.
- The 3-hour Mendeley archive has 1,224 WAVs, 1,224 text files, and 1,224 pipe-delimited metadata rows; all IDs match. WAV headers are mixed 44.1/22.05 kHz, mono/stereo. The publisher names four volunteers, but filenames have 11 `LJ...` prefixes and the metadata has no speaker field, so speaker IDs are unresolved.
- Addis AI's Sagalee entry is a mirror. Its [Waxal Oromo TTS merged listing](https://huggingface.co/datasets/b1n1yam/waxal-orm-tts-merged) points to `google/WaxalNLP` `orm_asr`; it is WAXAL-derived, not new independent audio.

### Afrivoice measured splits and WAXAL warning

The local Oromo manifests total 118,243 records and about 603.99 hours. Train has 107,098 rows / 548.91 hours, including 38,185 labeled rows / 189.59 hours. Dev has 5,645 rows / 27.52 hours, including 3,078 labeled rows / 14.43 hours. Test has 5,500 rows / 27.56 hours, including 3,782 labeled rows / 18.23 hours. Speaker IDs are disjoint across these root splits (512 / 23 / 24 unique IDs). The source card reports one more general-unscripted row than the downloaded manifests (65,555 vs. 65,554).

The labeled Afrivoice counts by split exactly equal WAXAL v2.0's labeled counts. This is a strong duplication warning, but not yet an exact content match. Do not count Afrivoice's labeled hours as independent of WAXAL until an exact ID/text/audio audit is done.

## 1. What the Afrivoice labels mean

- **Scripted:** a speaker reads prepared text; the dataset has a `script` field for the intended text.
- **Unscripted:** more spontaneous or prompted speech. The `transcription` field may contain a human transcript or be null.
- **Expert:** a separate recording category/register. “Transcribed expert” means an Expert-category clip has a transcript; it does **not** mean an expert transcriber supplied it.
- **Transcribed:** a text target is available for that audio. It is usable as supervised ASR data after alignment/quality checks. Untranscribed audio needs new verified labels or must be treated as pseudo-labeled data.

The Afrivoice card reports Oromo scripted audio (111.93 h), transcribed unscripted audio (80.44 h), and transcribed Expert audio (29.88 h), plus a larger untranscribed pool. The proposed workflow is a reasonable bootstrap strategy, with this refinement: train first on **all genuine transcript/audio pairs**, not just scripted data. Then run inference only on rows with no transcript. Treat those outputs as pseudo-labels, confidence-filter them, and manually review samples before recycling them. Keep speakers and evaluation recordings held out.

## 2. Is there enough data, and how should it be used?

There is enough speech to begin meaningful fine-tuning of a **pretrained ASR model**. There is not yet a defensible single count of unique training hours: published durations include dev/test data, Open Bible’s train-hour total is not separately reported, and the new sources have not been overlap-audited. The mix also includes narrow-domain and single-speaker speech. It is suitable for adaptation experiments, not a claim that the collection is sufficient to pretrain a robust model from scratch.

A safe first ASR mix would use only train rows from WAXAL, Sagalee, Dataset.ET, and Open Bible; consider FLEURS and the single-speaker Mendeley set as controlled supplements. Before pooling:

1. Preserve source, revision, original split, speaker, domain, duration, text, and license in one manifest.
2. Compare normalized transcripts and decoded audio hashes across sources; check speaker leakage and transcript/audio alignment. The existing zero-overlap audit covered Dataset.ET, Sagalee, WAXAL v2.0, and Leyu only—not Open Bible, FLEURS, or Mendeley.
3. Use domain-balanced sampling rather than simply concatenating rows. Read speech, image-prompted speech, Bible text, and one-speaker narration behave differently.
4. Keep each source’s validation/test split out of training and tuning, and report results separately by source/domain.

For model initialization, compare a general multilingual pretrained ASR checkpoint with an Oromo-fine-tuned checkpoint. The repository’s Ethio-ASR Oromo checkpoint is a useful control but was trained on WAXAL, so its WAXAL test performance is not an independent estimate. Addis Scribe Streaming Oromo is another candidate model, not data; check its OpenMDW-1.1 terms and 150-clip WAXAL benchmark IDs before independent comparison.

“Hear and speak” requires separate tasks: ASR is audio → text; TTS is text → audio. The current pool can support ASR fine-tuning. Mendeley’s 17-hour single-speaker data can support a one-voice TTS prototype, but not broad multi-speaker coverage. ASR training does not by itself create a TTS model.

**License decision before final pooling:** Sagalee is CC-BY-NC-4.0; WAXAL and Open Bible are CC-BY-SA-4.0; Dataset.ET, FLEURS, and the Mendeley source are CC-BY-4.0. Confirm commercial-use needs and retain attribution/terms with the manifest.

## Source links

- [OpenSLR SLR157 — Sagalee](https://openslr.org/157/)
- [Dataset.ET Afaan Oromoo Speech](https://dataset.et/dataset/afaan-oromoo-speech-v0-1-0)
- [Mendeley 17-hour TTS](https://data.mendeley.com/datasets/mpy85ns82z/1)
- [Mendeley 3-hour TTS](https://data.mendeley.com/datasets/hnvkvj589y/1)
- [Addis AI open-source portal](https://addisassistant.com/open-source)
- [Official Sagalee GitHub](https://github.com/turinaf/Sagalee)
- [AfriSpeech Open Bible Oromo](https://huggingface.co/datasets/AfriSpeech/open-bible-speech-african)
- [FLEURS](https://huggingface.co/datasets/google/fleurs)
