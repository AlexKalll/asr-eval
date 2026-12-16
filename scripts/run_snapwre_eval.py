"""Evaluate the four existing adapters on all official Snapwre Oromo splits."""

from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from importlib.metadata import version
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
import sys

from datasets import Audio, load_dataset
from huggingface_hub import HfApi, hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from data.manifest import build_and_validate, compute_sha256, write_checksums  # noqa: E402
from eval.eval import load_and_validate_predictions  # noqa: E402
from eval.normalizer import NORMALIZER_VERSION, normalize_oromo  # noqa: E402

DATASET = "snapwre/afaan-oromoo-speech"
SPLITS = ("train", "validation", "test")
GPU_MODELS = (("ethio-asr", "buzzasr"), ("mms", "sunbird-whisper"))
MODELS = ("ethio-asr", "mms", "buzzasr", "sunbird-whisper")


def audit_metadata(output: Path, revision: str) -> dict[str, set[str]]:
    metadata = hf_hub_download(DATASET, "metadata.csv", repo_type="dataset", revision=revision)
    with Path(metadata).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    clip_ids = [row["clip_id"] for row in rows]
    if not all(clip_ids) or len(clip_ids) != len(set(clip_ids)):
        raise ValueError("The dataset metadata contains blank or duplicate clip IDs")
    if {row["split"] for row in rows} != set(SPLITS):
        raise ValueError("The dataset metadata does not match the three expected splits")

    by_split = defaultdict(list)
    for row in rows:
        by_split[row["split"]].append(row)

    identifiers = {
        split: {row["clip_id"] for row in by_split[split]} for split in SPLITS
    }
    speakers = {
        split: {row["speaker_id"] for row in by_split[split] if row["speaker_id"]}
        for split in SPLITS
    }
    prompts = {split: {row["sentence"] for row in by_split[split]} for split in SPLITS}
    normalized = {
        split: {normalize_oromo(prompt) for prompt in prompts[split]} - {""}
        for split in SPLITS
    }
    audit = {
        "revision": revision,
        "metadata_sha256": compute_sha256(Path(metadata)),
        "splits": {
            split: {
                "clips": len(identifiers[split]),
                "speakers": len(speakers[split]),
                "exact_prompts": len(prompts[split]),
                "normalized_prompts": len(normalized[split]),
                "missing_speaker_ids": sum(not row["speaker_id"] for row in by_split[split]),
            }
            for split in SPLITS
        },
        "distinct_exact_prompts": len(set.union(*prompts.values())),
        "overlap": {
            f"{first} / {second}": {
                "speakers": len(speakers[first] & speakers[second]),
                "exact_prompts": len(prompts[first] & prompts[second]),
                "normalized_prompts": len(normalized[first] & normalized[second]),
            }
            for first, second in combinations(SPLITS, 2)
        },
    }
    audit_path = output / "metadata-audit.json"
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Metadata audit saved to {audit_path}", flush=True)
    print(json.dumps(audit, indent=2), flush=True)
    return identifiers


def export_manifests(
    output: Path, revision: str, identifiers: dict[str, set[str]]
) -> dict[str, Path]:
    manifests = {name: output / "manifests" / f"{name}.jsonl" for name in ("full", *SPLITS)}
    for split in SPLITS:
        dataset = load_dataset(DATASET, "default", split=split, revision=revision)
        ids = dataset["clip_id"]
        if set(ids) != identifiers[split] or len(ids) != len(identifiers[split]):
            raise ValueError(f"Parquet clip IDs differ from metadata.csv for {split}")
        dataset = dataset.cast_column("audio", Audio(decode=False))
        audio_dir = output / "audio" / split
        audio_dir.mkdir(parents=True, exist_ok=True)

        def records():
            for row in dataset:
                clip_id = row["clip_id"]
                audio = row["audio"]
                audio_bytes = audio["bytes"]
                if audio_bytes is None:
                    audio_bytes = Path(audio["path"]).read_bytes()
                audio_path = audio_dir / f"{clip_id}.flac"
                audio_path.write_bytes(audio_bytes)
                yield {
                    "id": clip_id,
                    "audio_path": str(audio_path),
                    "reference": row["sentence"],
                    "duration_sec": row["duration_s"],
                    "speaker_id": row["speaker_id"],
                    "condition": "read_speech",
                    "source": f"{DATASET}/{split}",
                }

        count = build_and_validate(records(), manifests[split])
        if count != len(ids):
            raise ValueError(f"Only {count} of {len(ids)} clips passed validation for {split}")

    manifests["full"].write_text(
        "".join(manifests[split].read_text(encoding="utf-8") for split in SPLITS),
        encoding="utf-8",
    )
    write_checksums(list(manifests.values()), output / "MANIFESTS.sha256")
    return manifests


def run_models(
    output: Path, manifests: dict[str, Path], expected_ids: set[str], batch_size: int
) -> list[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(ROOT / "src"), env.get("PYTHONPATH"))))

    def run_gpu(index: int, models: tuple[str, ...]) -> list[str]:
        failures = []
        for model in models:
            directory = output / "runs" / model
            directory.mkdir(parents=True, exist_ok=True)
            predictions = directory / "predictions.jsonl"
            log_path = directory / "run.log"
            print(f"Processing {model} on cuda:{index}. Log at {log_path}", flush=True)
            try:
                records = load_and_validate_predictions(predictions)
            except (FileNotFoundError, ValueError):
                records = []  # The baseline runner can recover a truncated final record.

            try:
                with log_path.open("a", encoding="utf-8") as log:
                    subprocess_options = {
                        "cwd": ROOT, "env": env, "stdout": log,
                        "stderr": subprocess.STDOUT, "check": True,
                    }
                    if {record["id"] for record in records} != expected_ids:
                        subprocess.run(
                            [sys.executable, "scripts/run_baseline.py",
                             "--model", model, "--manifest", str(manifests["full"]),
                             "--out", str(predictions), "--device", f"cuda:{index}",
                             "--batch-size", str(batch_size)],
                            **subprocess_options,
                        )
                    predicted_ids = {
                        record["id"] for record in load_and_validate_predictions(predictions)
                    }
                    if predicted_ids != expected_ids:
                        raise ValueError(
                            f"{len(expected_ids - predicted_ids)} missing and "
                            f"{len(predicted_ids - expected_ids)} unexpected predictions"
                        )
                    for split, manifest in manifests.items():
                        subprocess.run(
                            [sys.executable, "src/eval/eval.py", "--preds", str(predictions),
                             "--manifest", str(manifest), "--normalizer", "headline",
                             "--out", str(directory / split)],
                            **subprocess_options,
                        )
            except subprocess.CalledProcessError as error:
                failures.append(f"{model} exited with status {error.returncode}. See {log_path}")
            except ValueError as error:
                failures.append(f"{model} predictions failed validation. {error}")
            else:
                print(f"Finished {model}", flush=True)
        return failures

    with ThreadPoolExecutor(max_workers=len(GPU_MODELS)) as workers:
        jobs = [workers.submit(run_gpu, index, models) for index, models in enumerate(GPU_MODELS)]
        return [error for job in jobs for error in job.result()]


def write_summary(output: Path, revision: str, failures: list[str]) -> None:
    lines = [
        "# Snapwre Afaan Oromoo ASR evaluation", "",
        "The official test split is the headline benchmark. The full-corpus score includes train, validation, and test.",
        "Checkpoint exposure to the dataset during original training was not verified.", "",
        f"Dataset revision `{revision}`. Headline normalizer v{NORMALIZER_VERSION}.", "",
        "| Model | Split | Clips | Hours | WER (%) | CER (%) |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for model in MODELS:
        for split in ("test", "full", "validation", "train"):
            path = output / "runs" / model / split / "metrics.json"
            if not path.exists():
                lines.append(f"| {model} | {split} | — | — | — | — |")
                continue
            metrics = json.loads(path.read_text(encoding="utf-8"))["overall"]
            lines.append(
                f"| {model} | {split} | {metrics['n_utterances']} | {metrics['total_hours']:.4f} | "
                f"{metrics['wer']:.2f} | {metrics['cer']:.2f} |"
            )
    lines += ["", "[Metadata audit](metadata-audit.json) · [Manifest checksums](MANIFESTS.sha256)", ""]
    if failures:
        lines += ["## Incomplete runs", "", *(f"- {failure}" for failure in failures), ""]
    summary = output / "SUMMARY.md"
    summary.write_text("\n".join(lines), encoding="utf-8")
    print(f"Summary saved to {summary}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path.home() / "asr-eval-data/snapwre-orm")
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--audit-only", action="store_true", help="Inspect metadata without downloading audio")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")

    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    revision_path = output / "dataset-revision.txt"
    if revision_path.exists():
        revision = revision_path.read_text(encoding="utf-8").strip()
    else:
        revision = HfApi().dataset_info(DATASET).sha
        if not revision:
            raise ValueError("Could not resolve the dataset revision")
        revision_path.write_text(revision + "\n", encoding="utf-8")

    identifiers = audit_metadata(output, revision)
    if args.audit_only:
        return 0

    import torch

    if not torch.cuda.is_available() or torch.cuda.device_count() < len(GPU_MODELS):
        raise RuntimeError("The evaluation needs two visible CUDA GPUs")
    manifests = export_manifests(output, revision, identifiers)
    config = {
        "dataset_revision": revision,
        "manifest_sha256": compute_sha256(manifests["full"]),
        "batch_size": args.batch_size,
        "normalizer": f"headline v{NORMALIZER_VERSION}",
        "gpu_models": [list(models) for models in GPU_MODELS],
        "gpu_names": [torch.cuda.get_device_name(index) for index in range(len(GPU_MODELS))],
        "packages": {name: version(name) for name in ("torch", "transformers", "datasets", "jiwer")},
    }
    config_path = output / "run-config.json"
    if config_path.exists() and json.loads(config_path.read_text(encoding="utf-8")) != config:
        raise ValueError("The existing run configuration differs. Choose a new --out directory")
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    failures = run_models(output, manifests, set.union(*identifiers.values()), args.batch_size)
    write_summary(output, revision, failures)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
