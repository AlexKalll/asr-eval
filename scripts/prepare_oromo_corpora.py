"""Prepare Dataset.ET's official test set and Leyu's public Oromo shard."""

import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data.manifest import build_and_validate, compute_sha256  # noqa: E402
from eval.normalizer import normalize_oromo  # noqa: E402

SOURCES = {
    "snapwre": ("snapwre/afaan-oromoo-speech", "5b6f398c4da98454c4d018501a27f00f365c7de8", {
        "metadata.csv": "be4365171021f177cb71ccdcacf091db4733cd92dec4d99ddd37ff2a11070920",
        "data/test-00000-of-00001.parquet": "8ad758fed7aac8e2696507e927291bd8ea50772359af90d9b73b6603d5a4ac9c",
    }),
    "leyu": ("LeyuCompetition/benji-ethiopian-languages-speech-dataset", "2ad2b09430edff446156fd5ad227251a632c6a16", {
        "data/train-om.parquet": "f49851b43d9fd7fc7e01e7e5b97632f3a517bdffd62def53ff66d32b9ca46b68",
    }),
}
EXPECTED_COUNTS = {"snapwre": 316, "leyu": 386}


def audit_snapwre(path: Path) -> tuple[dict, dict]:
    groups = defaultdict(dict)
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            key = row["clip_id"]
            if not key or key in seen or not row["speaker_id"] or row["language"] != "om":
                raise ValueError("Invalid Snapwre metadata identity or language")
            seen.add(key)
            groups[row["split"]][key] = row

    if {key: len(value) for key, value in groups.items()} != {"train": 3032, "validation": 246, "test": 316}:
        raise ValueError("Unexpected Snapwre split coverage")
    speakers = {name: {r["speaker_id"] for r in rows.values()} for name, rows in groups.items()}
    prompts = {name: {r["sentence"] for r in rows.values()} for name, rows in groups.items()}
    normalized = {name: {normalize_oromo(p) for p in values} for name, values in prompts.items()}
    audit = {
        "speakers_per_split": {name: len(values) for name, values in speakers.items()},
        "split_overlap": {
            f"{a}/{b}": {"speakers": len(speakers[a] & speakers[b]), "exact_prompts": len(prompts[a] & prompts[b]),
                         "normalized_prompts": len(normalized[a] & normalized[b])}
            for a, b in combinations(sorted(groups), 2)
        },
    }
    return groups["test"], audit


def prepare(dataset: str, out: Path, ffmpeg: str, local: Path | None = None) -> None:
    repo, revision, hashes = SOURCES[dataset]
    files = {name: (local / Path(name).name if local else Path(
        hf_hub_download(repo, name, repo_type="dataset", revision=revision)
    )) for name in hashes}
    for name, path in files.items():
        if compute_sha256(path) != hashes[name]:
            raise ValueError(f"Dataset shard checksum mismatch: {name}")
    official = dataset == "snapwre"
    metadata, audit = audit_snapwre(files["metadata.csv"]) if official else ({}, {})
    shard = pq.ParquetFile(next(path for name, path in files.items() if name.endswith(".parquet")))
    directory = out / dataset
    audio_dir = directory / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    columns = ["audio", "speaker_id", "language"]
    columns += ["clip_id", "sentence", "duration_s"] if official else ["text", "dialect"]
    records = []
    with TemporaryDirectory() as tmp:
        input_audio = Path(tmp) / "source.m4a"
        for batch in shard.iter_batches(batch_size=32, columns=columns):
            for row in batch.to_pylist():
                if row["language"] != "om" or not row["speaker_id"]:
                    raise ValueError("Unexpected non-Oromo row or missing speaker ID")
                clip_id = row["clip_id"] if official else f"leyu-{len(records)+1:04d}"
                path = audio_dir / f"{len(records)+1:04d}.wav"
                payload = row["audio"]["bytes"]
                if official:
                    source = metadata[clip_id]
                    if source["speaker_id"] != row["speaker_id"] or source["sentence"] != row["sentence"]:
                        raise ValueError(f"Snapwre metadata does not match {clip_id}")
                    wave, rate = sf.read(io.BytesIO(payload), dtype="float32")
                    if (wave.ndim != 1 or rate != 16000
                            or abs(len(wave) / rate - row["duration_s"]) > 0.001
                            or abs(len(wave) / rate - float(source["duration_s"])) > 0.001):
                        raise ValueError(f"Unexpected Snapwre audio: {clip_id}")
                    sf.write(path, wave, rate, subtype="PCM_16")
                else:
                    input_audio.write_bytes(payload)
                    subprocess.run([ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(input_audio),
                                    "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(path)], check=True)
                info = sf.info(path)
                if info.channels != 1 or info.samplerate != 16000:
                    raise ValueError(f"Unexpected decoded audio: {clip_id}")
                records.append({"id": clip_id, "audio_path": path.relative_to(directory).as_posix(),
                                "reference": row["sentence"] if official else row["text"], "duration_sec": info.duration,
                                "speaker_id": row["speaker_id"], "dialect": row.get("dialect"),
                                "condition": "read_speech", "source": repo})
    if len(records) != EXPECTED_COUNTS[dataset] or (official and {r["id"] for r in records} != set(metadata)):
        raise ValueError(f"Unexpected audio coverage on {dataset}")
    manifest = directory / "manifest.jsonl"
    if build_and_validate(records, manifest, repo_root=directory) != len(records):
        raise ValueError(f"Preparation skipped rows on {dataset}")
    audit.update({"repository": repo, "revision": revision, "source_sha256": hashes,
                  "manifest_sha256": compute_sha256(manifest), "clips": len(records),
                  "hours": round(sum(r["duration_sec"] for r in records) / 3600, 4),
                  "speaker_count": len({r["speaker_id"] for r in records}),
                  "dialect_counts": dict(Counter(r["dialect"] or "unknown" for r in records)),
                  "clips_over_30s": sum(r["duration_sec"] > 30 for r in records),
                  "normalized_prompt_count": len({normalize_oromo(r["reference"]) for r in records})})
    (directory / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "audio" / "external")
    parser.add_argument("--dataset", choices=tuple(SOURCES), action="append")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--local", type=Path, help="Read pinned source files with their published basenames")
    args = parser.parse_args()
    for name in args.dataset or SOURCES:
        prepare(name, args.out.resolve(), args.ffmpeg, args.local)
