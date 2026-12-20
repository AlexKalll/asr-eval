# Next experiment: Meta Omnilingual ASR

**Status:** planned. The model has not been scored on our test sets.

**Question:** How does a broadly multilingual model compare with the two Ethio-ASR checkpoints on the same Afaan Oromo speech?

1. **Pin the candidate.** Start with Meta's `omniASR_CTC_300M_v2` and its reference implementation. Record the implementation version, checkpoint and tokenizer artifacts, and documented training sources. Meta's [per-language table](https://github.com/facebookresearch/omnilingual-asr/blob/main/per_language_results_table_7B_llm_asr.csv) includes `orm_Latn`, but that table is for a different, larger model. It does not give us an Oromo score for this CTC checkpoint. Meta's [inference guide](https://github.com/facebookresearch/omnilingual-asr/tree/main/src/omnilingual_asr/models/inference) says this CTC variant does not take a language prompt.
2. **Smoke-test before the full run.** Use a small fixed sample from both frozen manifests to check output script, clip-to-prediction alignment, and audio length. The WAXAL manifest has four clips over 30 seconds, one of which is 43.656 seconds. Meta's reference pipeline accepts clips under 40 seconds. Set a deterministic segmentation policy for long inputs before inspecting the results; rejoin each clip's segment transcripts in order and preserve the original clip ID. Record the policy and affected count.
3. **Score the same 4,950 clips.** Verify exact coverage and use the same headline Qubee normalizer and WER/CER. Report Sagalee and WAXAL separately, and state what is known about training overlap. Keep the monolingual Ethio-ASR rerun as the reference point.
4. **Write a run record.** Include the commands, environment, exact artifacts, results, failures, and the decision on which model to test next. Then coordinate with the team on the Snapwre holdout before adding timing and robustness metrics or considering fine-tuning.
