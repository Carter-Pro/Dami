"""Extract confidence from sherpa-onnx ASR result."""
def extract_asr_confidence(raw_confidence: float) -> float:
    return min(max(raw_confidence, 0.0), 1.0)
