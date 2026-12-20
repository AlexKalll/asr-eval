# Reevaluate Oromo ASR on Dataset.ET and Leyu

- **Base:** `iCog-Labs-Dev/asr-eval:main`
- **Compare:** `AlexKalll/asr-eval:feat/oromo-dataset-et-leyu-eval` (`5b5355a`)

## Summary

Prepare the pinned Dataset.ET official Afaan Oromoo test set and the Leyu Benji Oromo shard. Reevaluate the three checkpoints used in our earlier benchmarks with the existing Qubee scoring rules. Publish the dataset checks, aggregate results, and reproduction commands.

| Checkpoint | Dataset.ET test WER / CER | Leyu Benji WER / CER |
| --- | ---: | ---: |
| Ethio-ASR Oromo | 55.20% / 18.98% | 30.16% / 6.83% |
| Ethio-ASR Multilingual 600M | 57.07% / 20.43% | 31.50% / 7.12% |
| Meta Omnilingual CTC 300M v2 | 63.82% / 17.35% | 43.22% / 9.41% |

## Verification and caveats

- Scored all 316 Dataset.ET test clips and 386 Leyu Oromo clips for each model. A second run matched all six aggregate JSON files. Tests: 71 passed.
- Dataset.ET metadata shows zero speaker overlap between splits but seven prompts shared by validation and test. The training split shares no prompts with test.
- Leyu Benji has three Oromo speakers and publishes a train shard only. Treat the scores as an exploratory check on those recordings.
