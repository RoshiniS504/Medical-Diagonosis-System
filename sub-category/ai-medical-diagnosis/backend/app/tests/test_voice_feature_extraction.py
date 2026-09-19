"""Multi-disease expansion Sub-phase C: voice-acoustic feature extraction
(docs/06-dataset.md, docs/19-risk-register.md). Uses a synthetically
generated tone (not a real human voice recording, which can't be
fabricated for a test fixture) to validate the extraction *pipeline* runs
end-to-end and produces sane values for the 18 implemented features and
`None` for the 4 deliberately-unimplemented ones — this does **not**
validate extraction *accuracy* against real speech, only that the code
path works and returns the right shape.

Requires `praat-parselmouth` and `nolds` (both pinned in requirements.txt)
— like every other ML test in this project, written and carefully
reviewed but not executed in this sandbox (no Python interpreter here).
"""
import wave
from pathlib import Path

import numpy as np
import pytest

from app.ml.inference.voice_feature_extraction import UNIMPLEMENTED_FEATURES, VoiceExtractionError, extract_features
from app.ml.preprocessing.pipeline_parkinsons import FEATURE_COLUMNS


def _write_synthetic_vowel_wav(path: Path, duration_seconds: float = 2.0, f0_hz: float = 120.0) -> None:
    """A sustained tone with a few harmonics plus slight amplitude/frequency
    jitter — not a real voice, but enough signal structure (a clear
    fundamental frequency, harmonic content, non-zero perturbation) for
    pitch/jitter/shimmer analysis to run without erroring the way pure
    silence or white noise would."""
    sample_rate = 44100
    t = np.linspace(0, duration_seconds, int(sample_rate * duration_seconds), endpoint=False)
    signal = (
        0.6 * np.sin(2 * np.pi * f0_hz * t)
        + 0.3 * np.sin(2 * np.pi * f0_hz * 2 * t)
        + 0.1 * np.sin(2 * np.pi * f0_hz * 3 * t)
    )
    rng = np.random.default_rng(42)
    signal = signal * (1 + 0.01 * rng.normal(size=signal.shape))
    samples = (signal * 0.8 * 32767).astype(np.int16)

    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(samples.tobytes())


def test_extract_features_returns_all_22_feature_keys(tmp_path):
    wav_path = tmp_path / "vowel.wav"
    _write_synthetic_vowel_wav(wav_path)

    result = extract_features(wav_path)

    assert set(result.values.keys()) == set(FEATURE_COLUMNS)


def test_unimplemented_features_are_always_none(tmp_path):
    wav_path = tmp_path / "vowel.wav"
    _write_synthetic_vowel_wav(wav_path)

    result = extract_features(wav_path)

    for name in UNIMPLEMENTED_FEATURES:
        assert result.values[name] is None
    assert set(result.missing_features).issuperset(UNIMPLEMENTED_FEATURES)


def test_implemented_features_produce_plausible_values(tmp_path):
    wav_path = tmp_path / "vowel.wav"
    _write_synthetic_vowel_wav(wav_path, f0_hz=120.0)

    result = extract_features(wav_path)

    # A clean ~120Hz tone should be recovered within a reasonable margin.
    assert result.values["MDVP:Fo(Hz)"] is not None
    assert 100 < result.values["MDVP:Fo(Hz)"] < 140
    assert result.values["HNR"] is not None
    assert result.values["MDVP:Jitter(%)"] is not None
    assert result.values["MDVP:Jitter(%)"] >= 0


def test_recording_too_short_raises_extraction_error(tmp_path):
    wav_path = tmp_path / "too_short.wav"
    _write_synthetic_vowel_wav(wav_path, duration_seconds=0.1)

    with pytest.raises(VoiceExtractionError):
        extract_features(wav_path)
