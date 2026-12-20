"""Hydrate the frozen v2 manifests from the official, pinned test shards."""

import argparse
import io
import json
from pathlib import Path
import sys

from huggingface_hub import hf_hub_download
import librosa
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data.manifest import compute_sha256, validate_manifest  # noqa: E402

SOURCES = {
    "sagalee": (
        "turiabu/Sagalee", "059d8a295a29b43b17871ef57201beca3b22753f", "utterance_id",
        {"data/test-00000-of-00001.parquet": "e7335f929aa14f60db571daadf19af7de95918df882036aabc5468eba71b92d7"},
    ),
    "waxal": (
        "google/WaxalNLP", "bc7b22e6177b86aeb9a30f70ebc40b05fcdaf3cf", "id",
        {
            "data/ASR/orm/orm-test-00000.parquet": "d31fa08f3a53a20170282de5343b5f66a80df70efd12b1376b43651f08512b71",
            "data/ASR/orm/orm-test-00001.parquet": "726305e12788358f9f9f3672eb11d9bc8b0d261536e85939db398c5fc841722d",
        },
    ),
}


def frozen_manifest(dataset: str) -> tuple[Path, dict]:
    manifest = ROOT / "data" / "manifests" / f"{dataset}_test_manifest_v2.jsonl"
    meta = json.loads(manifest.with_suffix(".meta.json").read_text(encoding="utf-8"))
    if compute_sha256(manifest) != meta["sha256"]:
        raise ValueError(f"Frozen manifest checksum mismatch: {manifest}")
    return manifest, meta


def prepare(dataset: str, local_shards: Path | None = None) -> None:
    repo, revision, id_field, shards = SOURCES[dataset]
    manifest, meta = frozen_manifest(dataset)
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    expected = {row["id"]: row for row in rows}
    if len(expected) != len(rows) or len(rows) != meta["n_utterances"]:
        raise ValueError(f"Incorrect frozen manifest coverage for {dataset}")

    source_ids = set()
    for filename, expected_hash in shards.items():
        if local_shards is None:
            shard = Path(hf_hub_download(repo, filename, repo_type="dataset", revision=revision))
        else:
            shard = local_shards / Path(filename).name
        if compute_sha256(shard) != expected_hash:
            raise ValueError(f"Source shard checksum mismatch: {shard}")
        print(f"Verified {repo}@{revision}: {filename}", flush=True)
        for batch in pq.ParquetFile(shard).iter_batches(
            batch_size=32, columns=[id_field, "transcription", "speaker_id", "audio"]
        ):
            for row in batch.to_pylist():
                utt_id = str(row[id_field]).strip()
                if utt_id in source_ids:
                    raise ValueError(f"Duplicate source clip: {utt_id}")
                source_ids.add(utt_id)
                if utt_id not in expected:
                    continue
                frozen = expected[utt_id]
                if (row["transcription"].strip() != frozen["reference"]
                        or str(row["speaker_id"] or "unknown").strip() != frozen["speaker_id"]):
                    raise ValueError(f"Source reference or speaker mismatch for {utt_id}")
                data, sr = sf.read(io.BytesIO(row["audio"]["bytes"]), dtype="float32", always_2d=True)
                mono = data.mean(axis=1) if data.shape[1] > 1 else data[:, 0]
                if sr != 16000:
                    mono = librosa.resample(mono, orig_sr=sr, target_sr=16000)
                if abs(len(mono) / 16000 - frozen["duration_sec"]) > 0.001:
                    raise ValueError(f"Audio duration mismatch for {utt_id}")
                path = ROOT / frozen["audio_path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                sf.write(path, mono, 16000, subtype="PCM_16")

    missing = set(expected) - source_ids
    if missing or len(source_ids) - len(expected) != meta["n_excluded"]:
        raise ValueError(f"Test split coverage mismatch for {dataset}: {len(missing)} missing")
    validate_manifest(manifest, repo_root=ROOT)
    print(f"{dataset}: verified {len(rows)} clips, {meta['total_hours']} hours, "
          f"{meta['n_excluded']} exclusions; manifest {meta['sha256']}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=tuple(SOURCES), action="append")
    parser.add_argument("--local-shards", type=Path, help="Use local official filenames instead of downloading")
    args = parser.parse_args()
    for name in args.dataset or SOURCES:
        prepare(name, args.local_shards)
