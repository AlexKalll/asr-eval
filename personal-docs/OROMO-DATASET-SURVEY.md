# Public Afaan Oromo speech data: survey and fine-tuning plan

## Follow-up intake — 2026-12-25

This update supersedes earlier lines below that said Afrivoice and the 3-hour Mendeley dataset were not downloaded. The Afrivoice Oromo subset is now local at `data/audio/source/afrivoice-ethiopia-om/om/`; its fine-grained read-token access succeeded. Local manifests contain 118,243 rows, 45,045 with `script` or `transcription`. The labeled split counts exactly match WAXAL v2.0 (38,185 train / 3,078 dev / 3,782 test), a strong duplication warning that still needs a direct ID/text/audio audit.

The 3-hour Mendeley version-1 ZIP is downloaded and extracted under `data/audio/source/mendeley-oromo-tts-3h/`. It contains 1,224 matching WAV/text/metadata IDs. WAV headers are mixed 44.1/22.05 kHz and mono/stereo; the publisher names four volunteers, but 11 filename prefixes appear and the metadata has no speaker column, so the speaker mapping is unverified. Both new source folders have local `SOURCE.md` notes. No training or overlap audit has been run on these additions.

Local Afrivoice split details: train 107,098 rows / 548.91 h (38,185 labeled / 189.59 h); dev 5,645 / 27.52 h (3,078 labeled / 14.43 h); test 5,500 / 27.56 h (3,782 labeled / 18.23 h). The 559 `voice_creator_id`s are disjoint across these root splits. WAXAL v2.0 has exactly the same labeled row counts by split; exact content duplication is not yet proven.

The Mendeley 3-hour archive passed ZIP CRC checks; its 1,224 WAVs, 1,224 text files, and 1,224 metadata IDs match. The outer archive SHA-256 is `c3c0444236e41734ba5febeee663cb06a4575eaeff7a6b4d5f510dfee2cec5dd`. These new sources are pinned/local under Git-ignored `data/audio/source/`; no training or exact overlap audit has been run.

**Original survey checked:** 2026-12-21. Counts, durations, and licenses are publisher/Hugging Face claims unless noted otherwise.

## Bottom line

There is enough labeled audio to begin meaningful fine-tuning of a pretrained multilingual ASR model. A useful starting pool is the train splits of Sagalee, WAXAL Oromo, Dataset.ET, and—if its Bible domain is useful—Open Bible Oromo. The public cards report about 100 hours for Sagalee, 98 hours for Open Bible, and 9.8 hours for Dataset.ET, before adding WAXAL. These are whole-corpus totals, not a train-only total; retain all dev/test splits for evaluation.

The main constraints are **domain coverage, source duplication, and licenses**, not the raw number of dataset listings. In particular, do not add the Afrivoice, Professor, and Badrex Oromo counts together: they appear to be related releases from one upstream family, and the overlap with WAXAL has not been directly measured here.

## Best candidates

| Dataset | Published Oromo volume and structure | License/access | Assessment |
| --- | --- | --- | --- |
| [WAXAL Oromo ASR](https://huggingface.co/datasets/google/WaxalNLP), config `orm_asr` | Existing pinned v2.0 audit has 45,045 labeled clips: 38,185 train, 3,078 validation, 3,782 test. The wider config also contains unlabeled audio. | WAXAL's card lists the Digital Umuganda ASR contribution as CC-BY-SA-4.0. | Strong image-prompted/natural-speech source with a train split. Current Hub card describes v3.0.0; the existing repository audit and benchmark pin v2.0. Keep those revisions distinct and re-audit before moving to v3. |
| [Sagalee](https://huggingface.co/datasets/turiabu/Sagalee) | 53,573 clips, 100 hours: 50,008 train (93.6 h), 2,387 dev (4.2 h), 1,178 test (2.4 h), 283 speakers and multiple dialect regions. | CC-BY-NC-4.0. | Large, multi-speaker read-speech source. Good training volume, but the non-commercial condition rules it out for a commercial-use corpus unless terms change. |
| [Open Bible Resources — African Languages](https://huggingface.co/datasets/AfriSpeech/open-bible-speech-african), config `Oromo` | About 98 hours, 30,413 rows: 28,892 train and 1,521 test. Verse-aligned speech/text. | CC-BY-SA-4.0. | Best newly found substantial source. Useful read speech, but strongly Bible-domain-specific. The card's sample shows `SPEAKER_00`; verify the complete speaker count and split design before relying on it for speaker diversity. No overlap audit with project sources yet. |
| [Dataset.ET / Snapwre](https://huggingface.co/datasets/snapwre/afaan-oromoo-speech) | 3,594 clips, 9.843 h: 3,032 train, 246 validation, 316 test. | CC-BY-4.0. | Small supplementary source with usable splits. Existing audit found zero exact cross-corpus prompt/audio matches with Sagalee, WAXAL v2.0, and Leyu. Its validation and test share seven prompts, so do not use that pair as independent evaluation. |
| [FLEURS](https://huggingface.co/datasets/google/fleurs), config `om_et` | 1,761 rows: 1,701 train, 19 validation, 41 test; card describes roughly 10 hours of training supervision. | CC-BY-4.0. | Small, read/parallel-sentence source. Potential training supplement and a tiny test set; 19/41 evaluation rows are too few for a stable broad WER estimate. The Hub viewer confirms counts but cannot scan the large audio Parquet split. |

### Evaluation-only sources worth keeping separate

- [AfriVox v2 YT / `intronhealth/afrivox_in_the_wild`](https://huggingface.co/datasets/intronhealth/afrivox_in_the_wild): **463 Oromo clips / 1.48 h**, a human-checked YouTube set, with an evaluation-only `test` split. CC-BY-4.0; access requires accepting Hub conditions. No speaker IDs; group by video ID if auditing overlap.
- [AfriSwitch](https://huggingface.co/datasets/intronhealth/AfriSwitch): **1,217 Oromo clips / 4.25 h**, Oromo-English code-switched speech, test-only. CC-BY-NC-SA-4.0; access requires accepting Hub conditions. Useful for code-switch robustness, not general Oromo training.
- [LesanAI/Horn-ASR](https://huggingface.co/datasets/LesanAI/Horn-ASR), config `om`: **1,000 Oromo rows**, only a `test` split, with speaker, dialect, and domain metadata. CC-BY-SA-4.0. Possible additional held-out evaluation set; source overlap is not checked.
- FLEURS `om_et` validation/test can supplement evaluation, but its 19/41-row splits are very small.

## Sources and platforms from the follow-up

- [OpenSLR SLR157 — Sagalee](https://openslr.org/157/): the publisher offers a 10 GB `sagalee.7z` archive containing speech and transcripts under CC-BY-NC-4.0. This is the same Sagalee corpus already present as pinned full Parquet in local `data/audio/source/sagalee/`; do not add a second copy.
- [Dataset.ET — Afaan Oromoo Speech](https://dataset.et/dataset/afaan-oromoo-speech-v0-1-0): confirms 9.8 hours, 3,594 recordings, 74 speakers/contributors, and CC-BY-4.0. The pinned source is already in `data/audio/source/dataset-et/`.
- [Mendeley: Afaan Oromo Text to Speech Synthesis](https://data.mendeley.com/datasets/mpy85ns82z/1): the publisher reports 8,076 clips, about 17 hours, one male reader, 22.05 kHz mono PCM, original and normalized transcripts, and CC-BY-4.0. A matching-count Hugging Face mirror is now locally pinned under `data/audio/source/mendeley-oromo-tts/`. It may supplement ASR training, but the single speaker and TTS/read domain make it unsuitable as the main generalization source.
- [Mendeley: Afaan Oromoo Text-to-Speech Dataset](https://data.mendeley.com/datasets/hnvkvj589y/1): the publisher reports 1,224 clips / 3 h 11 min, four named volunteers, recordings with some background noise, and CC-BY-4.0. It may add a small multi-voice supplement. The page's public file tree did not load in the fetched view, and we have not downloaded or confirmed its audio/transcript file layout.
- [Addis AI open-source portal](https://addisassistant.com/open-source): useful index to public models and datasets. Its [Sagalee](https://huggingface.co/datasets/b1n1yam/Sagalee) entry is explicitly duplicated from `turiabu/Sagalee`. Its [Waxal Oromo TTS merged dataset](https://huggingface.co/datasets/b1n1yam/waxal-orm-tts-merged) exposes `source_dataset=google/WaxalNLP`, `source_config=orm_asr`, and `source_split=train`; treat it as WAXAL-derived rather than independent. The page reports 122k rows, a 151 GB repository, and CC-BY-SA-4.0; it was not downloaded because the project already has the pinned WAXAL v2.0 source.
- Addis AI also publishes [Addis Scribe Streaming for Oromo](https://huggingface.co/addisai/addis-scribe-oromo-streaming), a **model, not a dataset**, based on a 0.6B Nemotron streaming ASR model. Its card reports 21.1% WER on its 150-clip WAXAL benchmark and claims those clips were excluded from training. The model is OpenMDW-1.1 licensed; check its benchmark clip IDs against this repository's WAXAL test before using it as an independent comparison. This is a useful checkpoint candidate, subject to checking the license and local inference requirements.
- [Official Sagalee GitHub repository](https://github.com/turinaf/Sagalee): contains preparation/training recipes; the audio source is still the OpenSLR/Hugging Face corpus, not a separate dataset.
- Searches of [Zenodo](https://zenodo.org/search?q=Afaan%20Oromo%20speech) and [Kaggle](https://www.kaggle.com/datasets?search=afaan%20oromo%20speech) did not surface a verifiable new Oromo ASR package in the accessible results. Kaggle's search view is JavaScript-rendered. The [LDC catalog](https://catalog.ldc.upenn.edu/search?search=Oromo) was under maintenance during this check, so no LDC claim is made.

## Afrivoice scripted-to-unscripted plan

The proposed workflow is sound as **bootstrap/pseudo-labeling**, with one important refinement: use every row with a genuine transcript as supervised ASR data, not only the scripted subset. The Afrivoice Ethiopia card distinguishes scripted rows (`script`) from unscripted/expert rows (`transcription`, which can be null). It reports Oromo scripted speech (111.93 h), unscripted transcribed speech (80.44 h), expert transcribed speech (29.88 h), and a much larger additional untranscribed pool.

Recommended procedure:

1. Train on scripted plus already human-transcribed unscripted/expert rows, after checking transcript/audio alignment and creating speaker-disjoint train/dev/test splits.
2. Run inference only on untranscribed unscripted rows. Treat these outputs as pseudo-labels, confidence-filter them, and manually review a sample (or all training candidates where possible) before recycling them into training.
3. Keep held-out speakers and all evaluation audio out of both fine-tuning and pseudo-label selection. Because WAXAL's Oromo data is credited to Digital Umuganda and the Professor card flags possible common Afrivoice provenance, do not treat WAXAL test results as independent after training on Afrivoice-derived material.

The original [Afrivoice Ethiopia repository](https://huggingface.co/datasets/DigitalUmuganda/Afrivoice_Ethiopia) is access-controlled. Authenticated read succeeded, and only Oromo audio tarballs/manifests were downloaded to `data/audio/source/afrivoice-ethiopia-om/`; the token was not copied into Git.

## Related releases: treat as one source family until proven otherwise

- [Digital Umuganda Afrivoice Ethiopia](https://huggingface.co/datasets/DigitalUmuganda/Afrivoice_Ethiopia) is the upstream source identified by the other cards. Its repository requires signing in and accepting access conditions. The card reports Oromo scripted audio (111.93 h), unscripted transcribed audio (80.44 h), and expert transcribed audio (29.88 h); these figures total about 222.25 transcribed hours, while it also reports a much larger untranscribed pool.
- [Professor/oromo-speech-data](https://huggingface.co/datasets/Professor/oromo-speech-data) reports **38,138 clips / 189.2 h**, drawn from Afrivoice Ethiopia. Its card itself says WAXAL's Ethiopian ASR configurations, including Oromo, are strongly suspected to derive from the same Digital Umuganda collection. The card labels the pooled release CC-BY-4.0 but also says source licenses govern each clip; check the underlying terms.
- [badrex/ethiopian-speech-flat](https://huggingface.co/datasets/badrex/ethiopian-speech-flat) has an Oromo subset of **10,374 clips** and says it is part of the Afrivoices/Digital Umuganda initiative. [badrex/afaan_oromo-speech](https://huggingface.co/datasets/badrex/afaan_oromo-speech) shows the same 10,374 total, same 6,742/1,610/2,022 splits, 70-speaker count, locale, and matching sample rows. Treat these as one release/derivative, not two corpora. The flat card lists CC-BY-4.0; the Oromo-only card has no license statement and its README is empty.
- The repository's exact-overlap audit did **not** include Professor, Afrivoice, or Badrex. WAXAL/Afrivoice source overlap is a strong provenance warning, not a measured exact-match result. Do not pool these counts with WAXAL until source IDs, transcripts, and audio fingerprints have been checked.

## Other listings not ready for the training pool

- [KYAGABA/oromo_cleaned_dataset](https://huggingface.co/datasets/KYAGABA/oromo_cleaned_dataset): 50,214 rows, 130 speakers, train/validation/test, and 10.2 GB. The README is empty; source and license are not documented. Displayed durations range from 0.38 to 349 seconds, so it also needs duration/audio quality filtering.
- [KYAGABA/afaan_oromo_dataset_final](https://huggingface.co/datasets/KYAGABA/afaan_oromo_dataset_final): 4,925 train-only rows, 1.44 GB, with no useful dataset card, provenance, or license.
- [b1n1yam/afaan-oromo-tts](https://huggingface.co/datasets/b1n1yam/afaan-oromo-tts): 8,076 rows / 2.7 GB, one speaker, TTS-oriented. Its likely original is the Mendeley dataset above, whose page gives CC-BY-4.0; this mirror-to-source identity has not been hash-verified. Not a general multi-speaker ASR set.
- [Oromo Music Speech Recognition Corpus](https://huggingface.co/datasets/eyob7/oromo-music-speech-recognition-corpus): 120 rows / 44 MB, music/lyrics domain, license `other`; full preparation and terms are negotiated. Only consider for a separate singing/music task.
- Hugging Face search also returns mirrors of Sagalee, text-only Oromo corpora, empty audio repos, and broader multilingual datasets. Do not count a mirror as a new speech source without comparing source revisions and audio.
- Common Voice Oromo was not confirmed in this survey. The prior Hub API check returned 401, and the `om` audio-filter listing did not surface a Common Voice repo; this does not establish that no official download exists. Check Mozilla's current release catalog/access flow separately.
- Meta's public Omnilingual ASR corpus viewer has no `orm_Latn` config in the checked release; its existence in a model results table is not evidence of a downloadable Oromo corpus split.

## Recommended next work

1. Decide whether commercial use is required. Sagalee is CC-BY-NC-4.0; AfriSwitch is CC-BY-NC-SA-4.0. WAXAL and Open Bible carry share-alike terms. Record source-level attribution/terms before choosing a distributable model or dataset.
2. Open Bible Oromo, Mendeley 17-hour TTS, and FLEURS `om_et` are pinned locally under `data/audio/source/` with source-specific `SOURCE.md` notes. Inspect their rows, hours by split, speakers, domains, and duration outliers before training; decide separately whether to obtain the 3-hour Mendeley package.
3. Run the exact-text/decoded-PCM audit over each new source against the four already audited corpora. Also check near-duplicates, speaker IDs, and train/dev/test leakage within each new source. Start with Open Bible and the Mendeley/Bible text overlap, then investigate the Afrivoice/Badrex family after access is accepted.
4. Keep tests out of training and tuning. Preserve the existing benchmark test sources. Add Open Bible test, AfriVox, AfriSwitch, and Lesan Horn as separate domain evaluations after checking overlap.
5. For a first fine-tune, use only vetted train splits and construct a source/domain-balanced manifest. Keep dev sets for model selection and report read speech, image-prompted speech, and in-the-wild/code-switched results separately.

## Sources checked

- [Hugging Face audio datasets tagged Oromo (`om`)](https://huggingface.co/datasets?language=language%3Aom&modality=modality%3Aaudio)
- [Hugging Face dataset search: Oromo](https://huggingface.co/datasets?search=Oromo)
- [OpenSLR SLR157](https://openslr.org/157/), [Dataset.ET](https://dataset.et/dataset/afaan-oromoo-speech-v0-1-0), [Mendeley 17-hour TTS](https://data.mendeley.com/datasets/mpy85ns82z/1), [Mendeley 3-hour TTS](https://data.mendeley.com/datasets/hnvkvj589y/1), [Addis AI](https://addisassistant.com/open-source), and the official [Sagalee GitHub](https://github.com/turinaf/Sagalee) links supplied/checked for this follow-up.
- Dataset cards linked inline above; inspected on 2026-12-21.
