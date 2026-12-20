"""Run Meta Omnilingual ASR CTC 300M v2 on the frozen Oromo v2 manifests."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data.manifest import compute_sha256  # noqa: E402
from eval.eval import evaluate, load_and_validate_predictions  # noqa: E402
from eval.normalizer import normalize_oromo  # noqa: E402

DATASETS = ("sagalee", "waxal")
MODEL_CARD = "omniASR_CTC_300M_v2"
ASSETS = {
    "omniASR-CTC-300M-v2.pt": "8ce340ada22435d189908a8af67e3bb04899b6f2f5329d036248b9c3e38d2b50",
    "omniASR_tokenizer_written_v2.model": "8aa11a1092142ef472537476ef6e76541123e2f0d789b79f3ebd119008240b1e",
}
SAMPLE_RATE = 16000
MAX_SEGMENT_SAMPLES = 30 * SAMPLE_RATE


def segment_bounds(n_samples: int, limit: int = MAX_SEGMENT_SAMPLES) -> list[tuple[int, int]]:
    """Split into equal (within one sample), ordered, non-overlapping segments."""
    if n_samples <= 0 or limit <= 0:
        raise ValueError("Audio and segment limit must be non-empty")
    count = (n_samples + limit - 1) // limit
    return [(i * n_samples // count, (i + 1) * n_samples // count) for i in range(count)]


def load_frozen_manifest(dataset: str) -> tuple[Path, str, list[dict]]:
    path = ROOT / "data" / "manifests" / f"{dataset}_test_manifest_v2.jsonl"
    meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    digest = compute_sha256(path)
    if digest != meta["sha256"]:
        raise ValueError(f"Frozen manifest checksum mismatch: {path}")
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != meta["n_utterances"] or len({row["id"] for row in rows}) != len(rows):
        raise ValueError(f"Unexpected frozen manifest coverage: {path}")
    return path, digest, rows


def load_pipeline(assets: Path, device: str):
    import torch

    checkpoint, tokenizer = [assets.resolve() / filename for filename in ASSETS]
    for path in (checkpoint, tokenizer):
        if compute_sha256(path) != ASSETS[path.name]:
            raise ValueError(f"Download checksum mismatch: {path}")

    # Point the reference loader at the exact, verified local artifacts.
    with TemporaryDirectory(prefix="asr-omni-cards-") as directory:
        tokenizer_card = {
            "name": "asr_eval_omni_tokenizer", "tokenizer_family": "char_tokenizer", "tokenizer": tokenizer.as_uri(),
        }
        model_card = {
            "name": "asr_eval_omni_ctc", "model_family": "wav2vec2_asr", "model_arch": "300m_v2",
            "checkpoint": checkpoint.as_uri(), "tokenizer_ref": tokenizer_card["name"],
        }
        Path(directory, "benchmark.yaml").write_text(
            f"{json.dumps(tokenizer_card)}\n---\n{json.dumps(model_card)}\n", encoding="utf-8",
        )
        previous = os.environ.get("FAIRSEQ2_USER_ASSET_DIR")
        os.environ["FAIRSEQ2_USER_ASSET_DIR"] = directory
        try:
            from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline

            return ASRInferencePipeline(model_card["name"], device=device, dtype=torch.float32)
        finally:
            if previous is None:
                os.environ.pop("FAIRSEQ2_USER_ASSET_DIR", None)
            else:
                os.environ["FAIRSEQ2_USER_ASSET_DIR"] = previous


def transcribe_rows(pipeline, rows: list[dict], audio_root: Path, batch_size: int) -> list[dict]:
    records = []
    for start in range(0, len(rows), batch_size):
        group = rows[start : start + batch_size]
        segments, counts = [], []
        for row in group:
            audio, rate = sf.read(audio_root / row["audio_path"], dtype="float32")
            if rate != SAMPLE_RATE or audio.ndim != 1 or abs(len(audio) / rate - row["duration_sec"]) > 0.001:
                raise ValueError(f"Audio does not match the frozen 16 kHz mono manifest: {row['id']}")
            bounds = segment_bounds(len(audio))
            counts.append(len(bounds))
            segments.extend({"waveform": audio[a:b], "sample_rate": rate} for a, b in bounds)
        texts = pipeline.transcribe(segments, batch_size=batch_size)
        if len(texts) != len(segments) or not all(isinstance(text, str) for text in texts):
            raise ValueError("Model output did not match the input segments")
        offset = 0
        for row, count in zip(group, counts, strict=True):
            transcription = " ".join(text.strip() for text in texts[offset : offset + count] if text.strip())
            records.append({**row, "hypothesis": transcription, "segment_count": count})
            offset += count
        if len(records) == len(rows) or len(records) % (batch_size * 25) == 0:
            print(f"Decoded {len(records)}/{len(rows)} clips", flush=True)
    return records


def main() -> None:
    import torch

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True, help="Directory containing the official model and tokenizer")
    parser.add_argument("--audio-root", type=Path, default=ROOT, help="Repository root containing the hydrated data/audio")
    parser.add_argument("--dataset", choices=DATASETS, action="append")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True, help="Fresh output directory under result/ (ignored by Git)")
    parser.add_argument("--smoke", action="store_true", help="Decode the first seven clips plus the longest per dataset")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    args.out.mkdir(parents=True, exist_ok=False)
    config = {
        "model_card": MODEL_CARD, "asset_sha256": ASSETS, "smoke": args.smoke,
        "device": torch.cuda.get_device_name(args.device) if args.device.startswith("cuda") else args.device,
        "batch_size": args.batch_size, "decoding": "greedy CTC, FP32, no language prompt",
        "max_segment_seconds": MAX_SEGMENT_SAMPLES / SAMPLE_RATE,
        "packages": {name: version(name) for name in ("omnilingual-asr", "fairseq2", "fairseq2n", "torch", "torchaudio", "jiwer", "soundfile")},
    }
    (args.out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    pipeline = load_pipeline(args.assets, args.device)

    for dataset in dict.fromkeys(args.dataset or DATASETS):
        manifest, digest, rows = load_frozen_manifest(dataset)
        if args.smoke:
            longest = max(rows, key=lambda row: row["duration_sec"])
            rows = [row for row in rows if row["id"] != longest["id"]][:7] + [longest]
        print(f"{dataset}: {len(rows)} clips from {digest}", flush=True)
        predictions = transcribe_rows(pipeline, rows, args.audio_root, args.batch_size)
        directory = args.out / dataset
        directory.mkdir()
        pred_path = directory / "predictions.jsonl"
        with pred_path.open("w", encoding="utf-8") as handle:
            for row in predictions:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        checked = load_and_validate_predictions(pred_path)
        if [row["id"] for row in checked] != [row["id"] for row in rows]:
            raise ValueError(f"Prediction IDs do not match {dataset}")
        aggregate = {
            "manifest_sha256": digest, "n_predictions": len(checked),
            "n_segmented": sum(row["segment_count"] > 1 for row in checked),
            "n_empty_after_normalization": sum(not normalize_oromo(row["hypothesis"]) for row in checked),
        }
        if not args.smoke:
            for normalizer in ("headline", "hudhaa_blind"):
                metrics = evaluate(pred_path, directory / normalizer, normalizer_name=normalizer, manifest_path=manifest)
                if metrics["overall"]["n_utterances"] != len(rows):
                    raise ValueError(f"Unexpected scored coverage for {dataset}")
                aggregate[normalizer] = metrics["overall"]
        (directory / "aggregate.json").write_text(json.dumps(aggregate, indent=2) + "\n", encoding="utf-8")
        print(f"{dataset}: {json.dumps(aggregate)}", flush=True)


if __name__ == "__main__":
    main()
