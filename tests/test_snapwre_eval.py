import csv
import json

import run_snapwre_eval


def test_metadata_audit_distinguishes_exact_and_normalized_prompt_overlap(tmp_path, monkeypatch):
    metadata = tmp_path / "metadata.csv"
    with metadata.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows([
            ("clip_id", "split", "speaker_id", "sentence"),
            ("clip-train", "train", "speaker-a", "Akkam jirta?"),
            ("clip-valid", "validation", "speaker-b", "Guyyaa gaarii"),
            ("clip-test", "test", "speaker-c", "Akkam jirta"),
        ])
    monkeypatch.setattr(run_snapwre_eval, "hf_hub_download", lambda *args, **kwargs: str(metadata))

    ids = run_snapwre_eval.audit_metadata(tmp_path, "test-revision")

    assert ids == {
        "train": {"clip-train"},
        "validation": {"clip-valid"},
        "test": {"clip-test"},
    }
    audit = json.loads((tmp_path / "metadata-audit.json").read_text(encoding="utf-8"))
    assert audit["distinct_exact_prompts"] == 3
    assert audit["overlap"]["train / test"] == {
        "speakers": 0,
        "exact_prompts": 0,
        "normalized_prompts": 1,
    }
