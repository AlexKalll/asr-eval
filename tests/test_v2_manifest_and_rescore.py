"""Tests for Stage 5 v2 manifests, exclusions, --manifest scoring, and Sagalee regression."""

import csv
import json
from pathlib import Path

import pytest

from build_manifest import build_v2_manifest
from eval.eval import evaluate


def test_waxal_v2_manifest_has_3765_rows_and_excludes_17_ids():
    v1_path = Path("data/manifests/waxal_test_manifest.jsonl")
    v2_path = Path("data/manifests/waxal_test_manifest_v2.jsonl")
    excl_path = Path("data/exclusions/waxal_test_exclusions.csv")

    v1_ids = [json.loads(l)["id"] for l in v1_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    v2_ids = [json.loads(l)["id"] for l in v2_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    with excl_path.open("r", encoding="utf-8", newline="") as fh:
        excl_ids = [r["id"].strip() for r in csv.DictReader(fh)]

    assert len(v1_ids) == 3782
    assert len(excl_ids) == 17
    assert len(v2_ids) == 3765
    assert set(v2_ids).isdisjoint(set(excl_ids))
    assert v2_ids == [i for i in v1_ids if i not in set(excl_ids)]


def test_build_v2_manifest_fails_on_unknown_excluded_id(tmp_path: Path):
    v1_path = tmp_path / "v1.jsonl"
    v1_path.write_text(
        json.dumps({"id": "u1", "audio_path": "a.wav", "reference": "har'a", "duration_sec": 1.0}) + "\n",
        encoding="utf-8",
    )
    excl_path = tmp_path / "excl.csv"
    excl_path.write_text("id,problem_type,note\nmissing_id,1_unrelated,hand-reviewed\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing_id"):
        build_v2_manifest(v1_path, tmp_path / "v2.jsonl", exclusions_path=excl_path)


def test_sagalee_v2_scores_equal_v1_scores_exactly(tmp_path: Path):
    preds = Path("result/sagalee/mms/predictions.jsonl")
    v1_manifest = Path("data/manifests/sagalee_test_manifest.jsonl")
    v2_manifest = Path("data/manifests/sagalee_test_manifest_v2.jsonl")

    m_v1 = evaluate(preds, tmp_path / "v1", manifest_path=v1_manifest)
    m_v2 = evaluate(preds, tmp_path / "v2", manifest_path=v2_manifest)

    assert m_v2["overall"] == m_v1["overall"]
    assert m_v2["slices"]["dialect"] == m_v1["slices"]["dialect"]
    assert m_v2["manifest_sha256"] is not None
