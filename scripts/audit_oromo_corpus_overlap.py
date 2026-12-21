"""Audit exact normalized-transcript and decoded-PCM overlap across Oromo corpora."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from hashlib import sha256
import io
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
import soxr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from eval.normalizer import NORMALIZER_VERSION, normalize_oromo  # noqa: E402

TARGET_SR = 16000
SOURCE_SPECS = {
    "dataset_et_source": {
        "repo": "snapwre/afaan-oromoo-speech",
        "revision": "5b6f398c4da98454c4d018501a27f00f365c7de8",
        "relative_root": "dataset-et",
        "patterns": ["data/train-*.parquet", "data/validation-*.parquet", "data/test-*.parquet"],
        "expected_files": 9,
        "id_field": "clip_id",
        "text_field": "sentence",
    },
    "sagalee_source": {
        "repo": "turiabu/Sagalee",
        "revision": "059d8a295a29b43b17871ef57201beca3b22753f",
        "relative_root": "sagalee",
        "patterns": ["data/train-*.parquet", "data/dev-*.parquet", "data/test-*.parquet"],
        "expected_files": 41,
        "id_field": "utterance_id",
        "text_field": "transcription",
    },
    "waxal_orm_v2_source": {
        "repo": "google/WaxalNLP",
        "revision": "735f3682ba251d256dc096645d71fc522b0be51e",
        "relative_root": "waxal-orm-v2",
        "patterns": [
            "data/ASR/orm/orm-train-*.parquet",
            "data/ASR/orm/orm-validation-*.parquet",
            "data/ASR/orm/orm-test-*.parquet",
        ],
        "expected_files": 25,
        "id_field": "id",
        "text_field": "transcription",
    },
}
EXTERNAL_SPECS = {
    "leyu_benji": "leyu",
}


@dataclass(frozen=True)
class Record:
    clip_id: str
    split: str
    normalized_text: str
    pcm_sha256: str


def _canonical_pcm_sha256(audio, sample_rate: int) -> tuple[str, float]:
    """Hash mono 16 kHz PCM-16, matching the benchmark audio conversion."""
    if audio.ndim == 2:
        audio = audio.mean(axis=1)
    if audio.ndim != 1 or sample_rate <= 0:
        raise ValueError("Audio must decode as a waveform with a valid sample rate")
    if sample_rate != TARGET_SR:
        audio = soxr.resample(audio, sample_rate, TARGET_SR, quality="HQ")

    wav = io.BytesIO()
    sf.write(wav, np.asarray(audio, dtype=np.float32), TARGET_SR, format="WAV", subtype="PCM_16")
    wav.seek(0)
    pcm, actual_sr = sf.read(wav, dtype="int16", always_2d=True)
    if actual_sr != TARGET_SR or pcm.shape[1] != 1:
        raise ValueError("Canonical PCM conversion did not produce 16 kHz mono audio")
    payload = np.ascontiguousarray(pcm[:, 0], dtype="<i2").tobytes()
    return sha256(payload).hexdigest(), len(payload) / 2 / TARGET_SR


def _from_bytes(payload: bytes, clip_id: str) -> tuple[str, float]:
    try:
        audio, rate = sf.read(io.BytesIO(payload), dtype="float32", always_2d=True)
    except Exception as exc:
        raise ValueError(f"Cannot decode source audio for clip {clip_id}") from exc
    return _canonical_pcm_sha256(audio, rate)


def download_source_shards(source_root: Path) -> None:
    from huggingface_hub import snapshot_download

    for spec in SOURCE_SPECS.values():
        snapshot_download(
            repo_id=spec["repo"],
            repo_type="dataset",
            revision=spec["revision"],
            allow_patterns=spec["patterns"],
            local_dir=source_root / spec["relative_root"],
        )


def scan_parquet_source(name: str, source_root: Path) -> list[Record]:
    spec = SOURCE_SPECS[name]
    root = source_root / spec["relative_root"]
    paths = sorted({path for pattern in spec["patterns"] for path in root.glob(pattern)})
    if len(paths) != spec["expected_files"]:
        raise FileNotFoundError(
            f"{name}: expected {spec['expected_files']} pinned labeled Parquet shards under {root}, got {len(paths)}"
        )

    def scan_file(path: Path) -> list[Record]:
        records: list[Record] = []
        seen: set[str] = set()
        split = next((s for s in ("train", "validation", "dev", "test") if f"{s}-" in path.name), "unknown")
        parquet = pq.ParquetFile(path)
        for batch in parquet.iter_batches(
            batch_size=16,
            columns=[spec["id_field"], spec["text_field"], "audio"],
            use_threads=False,
        ):
            for row in batch.to_pylist():
                clip_id = str(row[spec["id_field"]]).strip()
                if not clip_id or clip_id in seen:
                    raise ValueError(f"{name}: blank or duplicate source ID {clip_id!r}")
                seen.add(clip_id)
                reference = row[spec["text_field"]]
                audio = row["audio"]
                if not isinstance(reference, str) or not isinstance(audio, dict) or not audio.get("bytes"):
                    raise ValueError(f"{name}: missing reference/audio bytes for {clip_id}")
                pcm_hash, _duration = _from_bytes(audio["bytes"], clip_id)
                records.append(Record(clip_id, split, normalize_oromo(reference), pcm_hash))
        return records

    records: list[Record] = []
    with ThreadPoolExecutor(max_workers=min(8, len(paths))) as pool:
        futures = {pool.submit(scan_file, path): path for path in paths}
        for future in as_completed(futures):
            part = future.result()
            records.extend(part)
            print(f"[{name}] scanned {futures[future].name}: {len(records)} clips accumulated", flush=True)
    if len({row.clip_id for row in records}) != len(records):
        raise ValueError(f"{name}: duplicate clip IDs across source splits")
    return records


def scan_external_manifest(name: str, external_root: Path) -> list[Record]:
    directory = external_root / EXTERNAL_SPECS[name]
    manifest = directory / "manifest.jsonl"
    audit = json.loads((directory / "audit.json").read_text(encoding="utf-8"))
    if sha256(manifest.read_bytes()).hexdigest() != audit["manifest_sha256"]:
        raise ValueError(f"{name}: external manifest checksum changed")

    records: list[Record] = []
    seen: set[str] = set()
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        clip_id = str(row["id"]).strip()
        if not clip_id or clip_id in seen:
            raise ValueError(f"{name}:{line_number}: blank or duplicate clip ID")
        seen.add(clip_id)
        audio_path = directory / row["audio_path"]
        audio, rate = sf.read(audio_path, dtype="float32", always_2d=True)
        pcm_hash, duration = _canonical_pcm_sha256(audio, rate)
        if abs(duration - float(row["duration_sec"])) > 0.001:
            raise ValueError(f"{name}: duration mismatch for {clip_id}")
        records.append(Record(clip_id, "train_only", normalize_oromo(row["reference"]), pcm_hash))
    if len(records) != audit["clips"]:
        raise ValueError(f"{name}: manifest has {len(records)} rows, audit expects {audit['clips']}")
    return records


def summarize(records: list[Record]) -> dict:
    by_text: dict[str, list[str]] = defaultdict(list)
    by_audio_records: dict[str, list[Record]] = defaultdict(list)
    splits = Counter(row.split for row in records)
    for row in records:
        if row.normalized_text:
            by_text[row.normalized_text].append(row.clip_id)
        by_audio_records[row.pcm_sha256].append(row)
    by_audio = {digest: [row.clip_id for row in group] for digest, group in by_audio_records.items()}
    duplicate_groups = [group for group in by_audio_records.values() if len(group) > 1]
    cross_split_groups = [group for group in duplicate_groups if len({row.split for row in group}) > 1]
    return {
        "clips": len(records),
        "splits": dict(sorted(splits.items())),
        "unique_normalized_prompts": len(by_text),
        "duplicate_prompt_extra_clips": sum(len(ids) - 1 for ids in by_text.values() if len(ids) > 1),
        "unique_decoded_pcm_fingerprints": len(by_audio),
        "duplicate_audio_extra_clips": sum(len(ids) - 1 for ids in by_audio.values() if len(ids) > 1),
        "duplicate_audio_groups": len(duplicate_groups),
        "cross_split_duplicate_audio_groups": len(cross_split_groups),
        "sample_cross_split_duplicate_audio_ids": [
            [{"id": row.clip_id, "split": row.split} for row in group]
            for group in cross_split_groups[:20]
        ],
        "texts": by_text,
        "audio": by_audio,
    }


def compare(left: dict, right: dict) -> dict:
    left_texts, right_texts = left["texts"], right["texts"]
    shared_texts = sorted(set(left_texts) & set(right_texts))
    left_audio, right_audio = left["audio"], right["audio"]
    shared_audio = sorted(set(left_audio) & set(right_audio))
    return {
        "shared_normalized_prompt_count": len(shared_texts),
        "matching_prompt_clip_pairs": sum(len(left_texts[t]) * len(right_texts[t]) for t in shared_texts),
        "shared_decoded_pcm_count": len(shared_audio),
        "matching_audio_clip_pairs": sum(len(left_audio[h]) * len(right_audio[h]) for h in shared_audio),
        "sample_prompt_ids": [
            {"left": left_texts[t][:5], "right": right_texts[t][:5]}
            for t in shared_texts[:10]
        ],
        "sample_audio_ids": [
            {"left": left_audio[h][:5], "right": right_audio[h][:5]}
            for h in shared_audio[:10]
        ],
    }


def audit_snapwre_test_alignment(source_records: list[Record], external_root: Path) -> dict:
    directory = external_root / "snapwre"
    manifest = directory / "manifest.jsonl"
    audit = json.loads((directory / "audit.json").read_text(encoding="utf-8"))
    if sha256(manifest.read_bytes()).hexdigest() != audit["manifest_sha256"]:
        raise ValueError("Dataset.ET test manifest checksum mismatch")
    source = {row.clip_id: row for row in source_records if row.split == "test"}
    test = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        clip_id = str(row["id"])
        audio, rate = sf.read(directory / row["audio_path"], dtype="float32", always_2d=True)
        pcm_hash, _duration = _canonical_pcm_sha256(audio, rate)
        test.append(Record(clip_id, "test", normalize_oromo(row["reference"]), pcm_hash))
    if len(test) != len(source) or {row.clip_id for row in test} != set(source):
        raise ValueError("Prepared Dataset.ET test set does not match its pinned source split")
    prompt_matches = sum(row.normalized_text == source[row.clip_id].normalized_text for row in test)
    pcm_matches = sum(row.pcm_sha256 == source[row.clip_id].pcm_sha256 for row in test)
    if prompt_matches != len(test) or pcm_matches != len(test):
        raise ValueError("Prepared Dataset.ET test audio/reference differs from the pinned source split")
    return {"clips": len(test), "source_manifest_sha256": audit["manifest_sha256"],
            "matching_normalized_references": prompt_matches, "matching_decoded_pcm": pcm_matches}


def render_report(summary: dict) -> str:
    lines = [
        "# Exact cross-corpus duplication audit",
        "",
        f"Decoded audio was downmixed to mono, resampled to 16 kHz, quantized to PCM-16, and hashed. References were compared after the project's Qubee normalizer v{summary['normalizer_version']}. This detects exact normalized prompt and identical decoded PCM sample sequences. It is not a fuzzy/paraphrase detector or a perceptual near-duplicate proof for lossy/re-encoded audio.",
        "",
        "## Coverage",
        "",
        "| Corpus | Rows | Splits | Unique normalized prompts | Duplicate audio rows | Cross-split duplicate groups |",
        "| --- | ---: | --- | ---: | ---: | ---: |",
    ]
    for name, data in summary["corpora"].items():
        lines.append(f"| {name} | {data['clips']} | {', '.join(f'{k}: {v}' for k, v in data['splits'].items())} | {data['unique_normalized_prompts']} | {data['duplicate_audio_extra_clips']} | {data['cross_split_duplicate_audio_groups']} |")
    lines.extend([
        "",
        "## Pairwise overlaps",
        "",
        "| Corpus A | Corpus B | Shared normalized prompts | Matching prompt pairs | Exact PCM matches |",
        "| --- | --- | ---: | ---: | ---: |",
    ])
    for item in summary["comparisons"]:
        lines.append(f"| {item['left']} | {item['right']} | {item['shared_normalized_prompt_count']} | {item['matching_prompt_clip_pairs']} | {item['shared_decoded_pcm_count']} |")
    lines.extend([
        "",
        "Sagalee's 208 within-source duplicate audio rows are retained for provenance and require separate split-by-split review; the `cross_split_duplicate_audio_groups` column shows whether any exact PCM group crosses train/dev/test. No source rows are automatically removed by this audit.",
        "",
        "## Prepared Dataset.ET test-set validation",
        "",
        f"The prepared Dataset.ET test WAVs match their rows in the pinned full source: {summary['dataset_et_prepared_test_alignment']['clips']} clip IDs, {summary['dataset_et_prepared_test_alignment']['matching_normalized_references']} normalized references, and {summary['dataset_et_prepared_test_alignment']['matching_decoded_pcm']} decoded PCM fingerprints.",
        "",
        "A match is surfaced for review and is not automatically removed. A zero exact-match count applies to the pinned full labeled Sagalee and WAXAL Oromo sources plus the prepared external Dataset.ET and Leyu corpora only after the audit completes.",
        "",
        "The small SoundWaveET Leyu Oromo sample listing is not included: it has three recordings and no usable clip-level transcript references, so it is not a benchmark set.",
        "",
        "Source revisions and per-clip IDs are stored in `result/oromo-overlap-audit/summary.json`; no transcript text is written to the report.",
        "",
    ])
    return "\n".join(lines)


def audit(source_root: Path, external_root: Path, out: Path, fetch_sources: bool = False) -> dict:
    if fetch_sources:
        download_source_shards(source_root)
    corpora: dict[str, list[Record]] = {}
    for name in SOURCE_SPECS:
        corpora[name] = scan_parquet_source(name, source_root)
    for name in EXTERNAL_SPECS:
        corpora[name] = scan_external_manifest(name, external_root)

    snapwre_alignment = audit_snapwre_test_alignment(corpora["dataset_et_source"], external_root)

    indexed = {name: summarize(records) for name, records in corpora.items()}
    comparisons = []
    for left, right in combinations(indexed, 2):
        comparisons.append({"left": left, "right": right, **compare(indexed[left], indexed[right])})
    summary = {
        "normalizer_version": NORMALIZER_VERSION,
        "source_revisions": {name: {"repo": spec["repo"], "revision": spec["revision"]} for name, spec in SOURCE_SPECS.items()},
        "corpora": {name: {k: v for k, v in item.items() if k not in {"texts", "audio"}} for name, item in indexed.items()},
        "dataset_et_prepared_test_alignment": snapwre_alignment,
        "comparisons": comparisons,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps({**summary, "comparisons": comparisons}, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render_report(summary), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=ROOT / "data" / "audio" / "source")
    parser.add_argument("--external-root", type=Path, default=ROOT / "data" / "audio" / "external")
    parser.add_argument("--out", type=Path, default=ROOT / "result" / "oromo-overlap-audit")
    parser.add_argument("--download-sources", action="store_true", help="Download pinned full Sagalee and WAXAL labeled Parquet splits first")
    args = parser.parse_args()
    result = audit(args.source_root, args.external_root, args.out, fetch_sources=args.download_sources)
    for comparison in result["comparisons"]:
        print(f"{comparison['left']} vs {comparison['right']}: "
              f"{comparison['shared_normalized_prompt_count']} prompt overlaps, "
              f"{comparison['shared_decoded_pcm_count']} exact PCM overlaps")
