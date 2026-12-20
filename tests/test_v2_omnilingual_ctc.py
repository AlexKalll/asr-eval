from pathlib import Path

import numpy as np
import pytest

import run_v2_omnilingual_ctc as runner


def test_long_clip_rejoins_segments_before_the_next_prediction(monkeypatch):
    size = runner.MAX_SEGMENT_SAMPLES + 1
    data = {"a.wav": np.arange(size, dtype=np.float32), "b.wav": np.arange(2, dtype=np.float32)}
    monkeypatch.setattr(runner.sf, "read", lambda path, dtype: (data[path.name], 16000))

    class FakePipeline:
        def transcribe(self, segments, *, batch_size):
            first, second, short = [s["waveform"] for s in segments]
            assert len(first) + len(second) == size
            assert max(len(first), len(second)) <= runner.MAX_SEGMENT_SAMPLES
            assert first[-1] + 1 == second[0]
            assert short.tolist() == [0, 1]
            return [" one ", "two", " next "]

    rows = [
        {"id": "a", "audio_path": "a.wav", "duration_sec": size / 16000, "reference": "first"},
        {"id": "b", "audio_path": "b.wav", "duration_sec": 2 / 16000, "reference": "second"},
    ]
    predicted = runner.transcribe_rows(FakePipeline(), rows, Path("."), 2)
    assert [(p["id"], p["hypothesis"]) for p in predicted] == [("a", "one two"), ("b", "next")]


def test_rejects_partial_inference_batch(monkeypatch):
    monkeypatch.setattr(runner.sf, "read", lambda path, dtype: (np.zeros(16), 16000))

    class PartialPipeline:
        def transcribe(self, segments, *, batch_size):
            return []

    rows = [{"id": "a", "audio_path": "a.wav", "duration_sec": 0.001}]
    with pytest.raises(ValueError, match="did not match"):
        runner.transcribe_rows(PartialPipeline(), rows, Path("."), 1)
