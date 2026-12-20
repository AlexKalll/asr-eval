"""Compare pinned Ethio-ASR checkpoints using the frozen v2 scoring pipeline."""

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

import torch

from prepare_v2_audio import ROOT, SOURCES, frozen_manifest

sys.path.insert(0, str(ROOT / "src"))
from eval.eval import evaluate, load_and_validate_predictions  # noqa: E402
from models.ethio_asr import EthioASRAdapter, EthioASRMultilingualAdapter  # noqa: E402
from run_baseline import run_inference  # noqa: E402

MODELS = {
    "ethio-oromo": (EthioASRAdapter, "badrex/Ethio-ASR-oromo", "9b1074af92478ee9146fb46bc9296a36b4ea6f77"),
    "ethio-multilingual": (
        EthioASRMultilingualAdapter, "badrex/Ethio-ASR-multilingual-600M", "5a099192a8a56f118d3515f70f5f44428fd29730",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=tuple(MODELS), required=True)
    parser.add_argument("--dataset", choices=tuple(SOURCES), action="append")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--out", type=Path, default=ROOT / "result" / "v2-ethio-ctc")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    out = args.out.resolve() / args.model
    os.chdir(ROOT)
    adapter_cls, model_id, revision = MODELS[args.model]
    config = {
        "model": model_id, "model_revision": revision,
        "device": torch.cuda.get_device_name(args.device) if args.device.startswith("cuda") else args.device,
        "batch_size": args.batch_size, "decoding": "greedy CTC, FP32",
        "packages": {name: version(name) for name in ("torch", "transformers", "librosa", "soundfile", "jiwer")},
    }
    config_path = out / "config.json"
    out.mkdir(parents=True, exist_ok=True)
    if config_path.exists() and json.loads(config_path.read_text()) != config:
        raise ValueError(f"Run settings changed; choose a new --out directory: {out}")
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    adapter = adapter_cls(model_id, args.device, revision=revision)

    for dataset in args.dataset or SOURCES:
        manifest, meta = frozen_manifest(dataset)
        expected = {row["id"]: row for row in map(json.loads, manifest.read_text().splitlines())}
        missing_audio = [r["id"] for r in expected.values() if not Path(r["audio_path"]).is_file()]
        if missing_audio:
            raise ValueError(f"{dataset}: {len(missing_audio)} missing clips; run prepare_v2_audio.py first")
        directory = out / dataset
        predictions = directory / "predictions.jsonl"
        run_inference(adapter, manifest, predictions, batch_size=args.batch_size)
        scored = {row["id"]: row for row in load_and_validate_predictions(predictions)}
        if scored.keys() != expected.keys() or any(
            row["reference"] != expected[key]["reference"] for key, row in scored.items()
        ):
            raise ValueError(f"Prediction IDs or references do not match {manifest}")
        results = {"dataset_revision": SOURCES[dataset][1], "manifest_sha256": meta["sha256"]}
        for normalizer in ("headline", "hudhaa_blind"):
            metrics = evaluate(predictions, directory / normalizer, normalizer_name=normalizer, manifest_path=manifest)
            if metrics["overall"]["n_utterances"] != len(expected):
                raise ValueError(f"Unexpected scored coverage for {dataset} ({normalizer})")
            results[normalizer] = metrics["overall"]
        (directory / "aggregate.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
