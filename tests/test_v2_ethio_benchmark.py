import json

import pytest

import prepare_v2_audio
from models.ethio_asr import EthioASRAdapter, EthioASRMultilingualAdapter


def test_manifest_tampering_is_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(prepare_v2_audio, "ROOT", tmp_path)
    directory = tmp_path / "data" / "manifests"
    directory.mkdir(parents=True)
    manifest = directory / "sagalee_test_manifest_v2.jsonl"
    manifest.write_text('{"id":"original"}\n')
    digest = prepare_v2_audio.compute_sha256(manifest)
    manifest.with_suffix(".meta.json").write_text(json.dumps({"sha256": digest}))
    assert prepare_v2_audio.frozen_manifest("sagalee")[0] == manifest
    manifest.write_text('{"id":"changed"}\n')
    with pytest.raises(ValueError, match="checksum mismatch"):
        prepare_v2_audio.frozen_manifest("sagalee")


def test_multilingual_adapter_removes_only_leading_language_marker(monkeypatch):
    adapter = EthioASRMultilingualAdapter.__new__(EthioASRMultilingualAdapter)
    monkeypatch.setattr(EthioASRAdapter, "transcribe", lambda self, batch: [
        "[orm] Afaan Oromoo", "[AMH] ሰላም", "jecha [ORM]", "[UNK] jecha",
    ])
    assert adapter.transcribe([]) == ["Afaan Oromoo", "ሰላም", "jecha [ORM]", "[UNK] jecha"]
