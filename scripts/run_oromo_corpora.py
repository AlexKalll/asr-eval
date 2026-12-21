"""Score pinned checkpoints on manifests produced by prepare_oromo_corpora.py."""

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from data.manifest import compute_sha256  # noqa: E402
from eval.eval import evaluate, load_and_validate_predictions  # noqa: E402

ETHIO = {
    "ethio-oromo": ("badrex/Ethio-ASR-oromo", "9b1074af92478ee9146fb46bc9296a36b4ea6f77"),
    "ethio-multilingual": ("badrex/Ethio-ASR-multilingual-600M", "5a099192a8a56f118d3515f70f5f44428fd29730"),
}
OMNI_ASSETS = {
    "omniASR-CTC-300M-v2.pt": "8ce340ada22435d189908a8af67e3bb04899b6f2f5329d036248b9c3e38d2b50",
    "omniASR_tokenizer_written_v2.model": "8aa11a1092142ef472537476ef6e76541123e2f0d789b79f3ebd119008240b1e",
}
PREFIX = re.compile(r"^\[(?:amh|tir|orm|sid|wal)\]\s*", re.IGNORECASE)
SAMPLE_RATE = 16000


def load_backend(model, device, batch_size, assets):
    if model in ETHIO:
        from huggingface_hub import snapshot_download
        from models.ethio_asr import EthioASRAdapter

        repo, revision = ETHIO[model]
        snapshot = snapshot_download(repo, revision=revision, allow_patterns=["*.json", "model.safetensors"])
        adapter = EthioASRAdapter(snapshot, device)
        if model == "ethio-multilingual":
            return lambda batch: [PREFIX.sub("", text) for text in adapter.transcribe(batch)]
        return adapter.transcribe

    import torch

    checkpoint, tokenizer = [assets.resolve() / name for name in OMNI_ASSETS]
    for path in (checkpoint, tokenizer):
        if compute_sha256(path) != OMNI_ASSETS[path.name]:
            raise ValueError(f"Model artifact checksum mismatch: {path}")
    with TemporaryDirectory() as directory:
        tokenizer_card = {"name": "oromo_eval_tokenizer", "tokenizer_family": "char_tokenizer", "tokenizer": tokenizer.as_uri()}
        model_card = {"name": "oromo_eval_omni", "model_family": "wav2vec2_asr", "model_arch": "300m_v2",
                      "checkpoint": checkpoint.as_uri(), "tokenizer_ref": tokenizer_card["name"]}
        Path(directory, "benchmark.yaml").write_text(f"{json.dumps(tokenizer_card)}\n---\n{json.dumps(model_card)}\n")
        previous = os.environ.get("FAIRSEQ2_USER_ASSET_DIR")
        os.environ["FAIRSEQ2_USER_ASSET_DIR"] = directory
        try:
            from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline

            pipeline = ASRInferencePipeline(model_card["name"], device=device, dtype=torch.float32)
        finally:
            if previous is None:
                os.environ.pop("FAIRSEQ2_USER_ASSET_DIR", None)
            else:
                os.environ["FAIRSEQ2_USER_ASSET_DIR"] = previous
    return lambda batch: pipeline.transcribe([{"waveform": wave, "sample_rate": SAMPLE_RATE} for wave in batch], batch_size=batch_size)


def segments(wave):
    size = len(wave)
    limit = 30 * SAMPLE_RATE
    count = (size + limit - 1) // limit
    return [wave[i * size // count : (i + 1) * size // count] for i in range(count)]


def inference(decode, rows, audio_root, batch_size):
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        chunks, counts = [], []
        for row in batch:
            wave, rate = sf.read(audio_root / row["audio_path"], dtype="float32")
            if rate != SAMPLE_RATE or wave.ndim != 1 or not len(wave) or abs(len(wave) / rate - row["duration_sec"]) > 0.001:
                raise ValueError(f"Audio mismatch for {row['id']}")
            clip_chunks = segments(wave)
            chunks.extend(clip_chunks)
            counts.append(len(clip_chunks))
        texts = []
        for i in range(0, len(chunks), batch_size):
            inputs = chunks[i : i + batch_size]
            outputs = decode(inputs)
            if len(outputs) != len(inputs) or not all(isinstance(text, str) for text in outputs):
                raise ValueError("Model returned incomplete or invalid predictions for a batch")
            texts.extend(outputs)
        index = 0
        for row, count in zip(batch, counts, strict=True):
            hypothesis = " ".join(text.strip() for text in texts[index : index + count] if text.strip())
            yield {**row, "hypothesis": hypothesis, "segment_count": count}
            index += count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=(*ETHIO, "omni-ctc-300m-v2"), required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "audio" / "external")
    parser.add_argument("--out", type=Path, default=ROOT / "result" / "oromo-corpora-scores")
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--dataset", choices=("snapwre", "leyu"), action="append")
    args = parser.parse_args()
    if args.batch_size < 1 or (args.model not in ETHIO and args.assets is None):
        parser.error("Use positive batch size and provide --assets for Omnilingual ASR")

    import torch

    out = args.out / args.model
    out.mkdir(parents=True, exist_ok=False)
    packages = ["torch", "jiwer", "soundfile"] + (["transformers"] if args.model in ETHIO else ["omnilingual-asr", "fairseq2", "fairseq2n"])
    config = {"model": args.model, "artifacts": ETHIO[args.model] if args.model in ETHIO else OMNI_ASSETS,
              "device": torch.cuda.get_device_name(args.device) if args.device.startswith("cuda") else args.device,
              "batch_size": args.batch_size, "decode": "greedy CTC, FP32", "max_segment_seconds": 30,
              "packages": {name: version(name) for name in packages}}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    decode = load_backend(args.model, args.device, args.batch_size, args.assets)
    for dataset in dict.fromkeys(args.dataset or ("snapwre", "leyu")):
        source = args.data / dataset
        audit = json.loads((source / "audit.json").read_text())
        manifest = source / "manifest.jsonl"
        if compute_sha256(manifest) != audit["manifest_sha256"]:
            raise ValueError(f"Manifest changed for {dataset}")
        rows = [json.loads(line) for line in manifest.read_text().splitlines()]
        directory = out / dataset
        directory.mkdir()
        predictions = directory / "predictions.jsonl"
        with predictions.open("w", encoding="utf-8") as f:
            for prediction in inference(decode, rows, source, args.batch_size):
                f.write(json.dumps(prediction, ensure_ascii=False) + "\n")
        scored = load_and_validate_predictions(predictions)
        if [r["id"] for r in scored] != [r["id"] for r in rows] or len(scored) != audit["clips"]:
            raise ValueError(f"Model coverage mismatch on {dataset}")
        aggregate = {"manifest_sha256": audit["manifest_sha256"], "clips": len(scored),
                     "segmented_clips": sum(row["segment_count"] > 1 for row in scored)}
        for normalizer in ("headline", "hudhaa_blind"):
            metrics = evaluate(predictions, directory / normalizer, normalizer_name=normalizer, manifest_path=manifest)
            if metrics["overall"]["n_utterances"] != len(scored):
                raise ValueError(f"Scored coverage mismatch on {dataset}")
            aggregate[normalizer] = metrics["overall"]
        (directory / "aggregate.json").write_text(json.dumps(aggregate, indent=2) + "\n")
        print(dataset, json.dumps(aggregate))


if __name__ == "__main__":
    main()
