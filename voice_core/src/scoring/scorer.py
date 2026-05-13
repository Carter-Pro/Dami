from __future__ import annotations
"""Multi-dimension confidence scorer: ASR 30% + Hotword 30% + LM 20% + Audio 20%."""
from voice_core.src.config.loader import get_config
from voice_core.src.scoring.asr_confidence import extract_asr_confidence
from voice_core.src.scoring.audio_quality import estimate_audio_quality
from voice_core.src.scoring.hotword_match import compute_hotword_match
from voice_core.src.scoring.lm_reasonability import compute_lm_reasonability


def compute_confidence(
    asr_text: str,
    raw_asr_confidence: float,
    audio_samples: list[float] | None = None,
    llm_url: str = "http://localhost:8000",
) -> dict[str, float]:
    cfg = get_config("scoring")
    w_asr = cfg.get("weight_asr", 0.30)
    w_hw = cfg.get("weight_hotword", 0.30)
    w_lm = cfg.get("weight_lm", 0.20)
    w_audio = cfg.get("weight_audio", 0.20)

    asr_conf = extract_asr_confidence(raw_asr_confidence)
    hw_score, matched = compute_hotword_match(asr_text)
    lm_score = compute_lm_reasonability(asr_text, llm_url)

    audio_quality = 1.0
    if audio_samples:
        aq = estimate_audio_quality(audio_samples)
        audio_quality = aq.get("quality_score", 1.0)

    total = w_asr * asr_conf + w_hw * hw_score + w_lm * lm_score + w_audio * audio_quality
    total = min(total, 1.0)

    return {
        "total": round(total, 4),
        "asr_confidence": round(asr_conf, 4),
        "hotword_match": round(hw_score, 4),
        "lm_reasonability": round(lm_score, 4),
        "audio_quality": round(audio_quality, 4),
        "matched_hotwords": matched,
    }
