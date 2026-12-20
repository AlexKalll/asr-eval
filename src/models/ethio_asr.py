"""Wav2Vec2-BERT CTC adapters for the Ethio-ASR checkpoints."""

import re

import numpy as np
import torch
from transformers import AutoModelForCTC, AutoProcessor

from models.base import BaseASRAdapter


class EthioASRAdapter(BaseASRAdapter):
    """Wav2Vec2-BERT CTC adapter for badrex/Ethio-ASR-oromo."""

    def __init__(self, model_id: str, device: str, revision: str | None = None) -> None:
        self.device = device
        self.processor = AutoProcessor.from_pretrained(model_id, revision=revision)
        self.model = AutoModelForCTC.from_pretrained(model_id, revision=revision).to(device)
        self.model.eval()

    def transcribe(self, batch_audio: list[np.ndarray]) -> list[str]:
        inputs = self.processor(
            batch_audio,
            sampling_rate=16000,
            return_tensors="pt",
            padding=True,
        )
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.inference_mode():
            logits = self.model(**inputs).logits

        pred_ids = torch.argmax(logits, dim=-1)
        texts = self.processor.batch_decode(pred_ids)
        return [t.strip() for t in texts]


class EthioASRMultilingualAdapter(EthioASRAdapter):
    """Remove the checkpoint's language ID prefix from its transcription."""

    LANGUAGE_PREFIX = re.compile(r"^\[(?:amh|tir|orm|sid|wal)\]\s*", re.IGNORECASE)

    def transcribe(self, batch_audio: list[np.ndarray]) -> list[str]:
        return [self.LANGUAGE_PREFIX.sub("", text) for text in super().transcribe(batch_audio)]
