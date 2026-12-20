from pathlib import Path

import numpy as np
import pytest

from run_oromo_corpora import SAMPLE_RATE, inference


def test_long_clip_keeps_one_prediction_and_preserves_the_next_clip(monkeypatch):
    n = 30 * SAMPLE_RATE + 1
    audio = {"a.wav": np.zeros(n), "b.wav": np.ones(SAMPLE_RATE)}
    monkeypatch.setattr("run_oromo_corpora.sf.read", lambda path, dtype: (audio[path.name], SAMPLE_RATE))
    rows = [
        {"id": "a", "audio_path": "a.wav", "duration_sec": n / SAMPLE_RATE},
        {"id": "b", "audio_path": "b.wav", "duration_sec": 1},
    ]
    tokens = iter((" first ", "second", "next"))
    result = list(inference(lambda batch: [next(tokens) for _ in batch], rows, Path("."), 2))
    assert [(r["id"], r["hypothesis"], r["segment_count"]) for r in result] == [
        ("a", "first second", 2), ("b", "next", 1),
    ]


def test_partial_decoder_batch_fails_before_assigning_transcripts(monkeypatch):
    monkeypatch.setattr("run_oromo_corpora.sf.read", lambda path, dtype: (np.ones(SAMPLE_RATE), SAMPLE_RATE))
    rows = [{"id": "a", "audio_path": "a.wav", "duration_sec": 1}]
    with pytest.raises(ValueError, match="incomplete or invalid"):
        list(inference(lambda batch: [], rows, Path("."), 1))
