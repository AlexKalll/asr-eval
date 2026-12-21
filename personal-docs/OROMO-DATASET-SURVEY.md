# Public Afaan Oromo speech data: survey and fine-tuning plan

**Checked:** 2026-12-21. This is a metadata/card survey; new sources below have not yet been downloaded or overlap-audited. Counts, durations, and licenses are publisher/Hugging Face claims unless noted otherwise.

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

## Related releases: treat as one source family until proven otherwise

- [Digital Umuganda Afrivoice Ethiopia](https://huggingface.co/datasets/DigitalUmuganda/Afrivoice_Ethiopia) is the upstream source identified by the other cards. Its repository requires signing in and accepting access conditions. The card reports Oromo scripted audio (111.93 h), unscripted transcribed audio (80.44 h), and expert transcribed audio (29.88 h); these figures total about 222.25 transcribed hours, while it also reports a much larger untranscribed pool.
- [Professor/oromo-speech-data](https://huggingface.co/datasets/Professor/oromo-speech-data) reports **38,138 clips / 189.2 h**, drawn from Afrivoice Ethiopia. Its card itself says WAXAL's Ethiopian ASR configurations, including Oromo, are strongly suspected to derive from the same Digital Umuganda collection. The card labels the pooled release CC-BY-4.0 but also says source licenses govern each clip; check the underlying terms.
- [badrex/ethiopian-speech-flat](https://huggingface.co/datasets/badrex/ethiopian-speech-flat) has an Oromo subset of **10,374 clips** and says it is part of the Afrivoices/Digital Umuganda initiative. [badrex/afaan_oromo-speech](https://huggingface.co/datasets/badrex/afaan_oromo-speech) shows the same 10,374 total, same 6,742/1,610/2,022 splits, 70-speaker count, locale, and matching sample rows. Treat these as one release/derivative, not two corpora. The flat card lists CC-BY-4.0; the Oromo-only card has no license statement and its README is empty.
- The repository's exact-overlap audit did **not** include Professor, Afrivoice, or Badrex. WAXAL/Afrivoice source overlap is a strong provenance warning, not a measured exact-match result. Do not pool these counts with WAXAL until source IDs, transcripts, and audio fingerprints have been checked.

## Other listings not ready for the training pool

- [KYAGABA/oromo_cleaned_dataset](https://huggingface.co/datasets/KYAGABA/oromo_cleaned_dataset): 50,214 rows, 130 speakers, train/validation/test, and 10.2 GB. The README is empty; source and license are not documented. Displayed durations range from 0.38 to 349 seconds, so it also needs duration/audio quality filtering.
- [KYAGABA/afaan_oromo_dataset_final](https://huggingface.co/datasets/KYAGABA/afaan_oromo_dataset_final): 4,925 train-only rows, 1.44 GB, with no useful dataset card, provenance, or license.
- [b1n1yam/afaan-oromo-tts](https://huggingface.co/datasets/b1n1yam/afaan-oromo-tts): 8,076 rows / 2.7 GB, one speaker, TTS-oriented, and no clearly stated license or provenance. Not a general multi-speaker ASR set as currently documented.
- [Oromo Music Speech Recognition Corpus](https://huggingface.co/datasets/eyob7/oromo-music-speech-recognition-corpus): 120 rows / 44 MB, music/lyrics domain, license `other`; full preparation and terms are negotiated. Only consider for a separate singing/music task.
- Hugging Face search also returns mirrors of Sagalee, text-only Oromo corpora, empty audio repos, and broader multilingual datasets. Do not count a mirror as a new speech source without comparing source revisions and audio.
- Common Voice Oromo was not confirmed in this survey. The prior Hub API check returned 401, and the `om` audio-filter listing did not surface a Common Voice repo; this does not establish that no official download exists. Check Mozilla's current release catalog/access flow separately.
- Meta's public Omnilingual ASR corpus viewer has no `orm_Latn` config in the checked release; its existence in a model results table is not evidence of a downloadable Oromo corpus split.

## Recommended next work

1. Decide whether commercial use is required. Sagalee is CC-BY-NC-4.0; AfriSwitch is CC-BY-NC-SA-4.0. WAXAL and Open Bible carry share-alike terms. Record source-level attribution/terms before choosing a distributable model or dataset.
2. Pin source revisions for WAXAL, Sagalee, Dataset.ET, Open Bible Oromo, and FLEURS `om_et`. Record transcript/audio counts, hours by split, speaker counts, domains, and duration outliers.
3. Run the existing exact-text/decoded-PCM audit over each new source against the four already audited corpora. Also check near-duplicates, speaker IDs, and train/dev/test leakage within each new source. Start with Open Bible and the Afrivoice/Badrex family.
4. Keep tests out of training and tuning. Preserve the existing benchmark test sources. Add Open Bible test, AfriVox, AfriSwitch, and Lesan Horn as separate domain evaluations after checking overlap.
5. For a first fine-tune, use only vetted train splits and construct a source/domain-balanced manifest. Keep dev sets for model selection and report read speech, image-prompted speech, and in-the-wild/code-switched results separately.

## Sources checked

- [Hugging Face audio datasets tagged Oromo (`om`)](https://huggingface.co/datasets?language=language%3Aom&modality=modality%3Aaudio)
- [Hugging Face dataset search: Oromo](https://huggingface.co/datasets?search=Oromo)
- Dataset cards linked inline above; inspected on 2026-12-21.
