import io

import numpy as np
import soundfile as sf

from audit_oromo_corpus_overlap import Record, _canonical_pcm_sha256, compare, summarize


def test_canonical_pcm_fingerprint_is_container_independent():
    source = np.rint(np.sin(np.arange(32_000, dtype=np.float32) * 0.03) * 30_000).astype(np.int16)
    decoded = []
    for container in ("WAV", "FLAC"):
        buf = io.BytesIO()
        sf.write(buf, source, 16_000, format=container, subtype="PCM_16")
        buf.seek(0)
        audio, rate = sf.read(buf, dtype="float32", always_2d=True)
        decoded.append(_canonical_pcm_sha256(audio, rate)[0])
    assert decoded[0] == decoded[1]


def test_overlap_audit_counts_only_exact_normalized_text_and_pcm():
    left = summarize([Record("a", "test", "shared words", "same-pcm"), Record("b", "train", "left only", "left-pcm")])
    right = summarize([Record("c", "test", "shared words", "same-pcm"), Record("d", "test", "other", "right-pcm")])
    result = compare(left, right)
    assert result["shared_normalized_prompt_count"] == 1
    assert result["matching_prompt_clip_pairs"] == 1
    assert result["shared_decoded_pcm_count"] == 1
    assert result["matching_audio_clip_pairs"] == 1
