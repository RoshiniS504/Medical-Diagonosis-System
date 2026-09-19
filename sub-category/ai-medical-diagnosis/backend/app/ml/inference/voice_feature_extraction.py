"""Extracts the parkinsons model's 22 voice-acoustic features from a WAV
recording (multi-disease expansion Sub-phase C).

Honesty over false precision (master prompt §91): of the 22 features in
`backend/app/ml/datasets/parkinsons/parkinsons.csv`, **18 are computed with
real, established libraries** — `praat-parselmouth` (the standard Python
binding to Praat, the de facto tool for exactly these measures) for the 16
classical fundamental-frequency/jitter/shimmer/noise measures, and `nolds`
for DFA and correlation dimension (D2). **The remaining 4 — RPDE, spread1,
spread2, PPE — are deliberately left unimplemented (always `None`).** These
are nonlinear-dynamics measures from Little et al.'s original bespoke
research code with no established library equivalent; a from-scratch
reimplementation risks silently producing plausible-looking but wrong
numbers, which is worse than the honest alternative of leaving them missing
for the model's own imputer to handle (the same pattern this project
already used for heart_disease's `cp`/`slope` gap before that was
resolved by switching datasets — this one doesn't resolve the same way,
since there is no alternate voice dataset to switch to).

Two separable steps, so the (pure, no-external-process) extraction logic
is testable without ffmpeg installed:

- `convert_to_wav()`: shells out to ffmpeg to transcode whatever the
  browser recorded (webm/ogg/opus) to a standard WAV file.
- `extract_features()`: pure parselmouth/nolds analysis of an existing WAV.

Praat call parameters below (`0.0001, 0.02, 1.3` for jitter;
`0.0001, 0.02, 1.3, 1.6` for shimmer) are Praat's own standard/default
period-detection thresholds — the canonical parameter set used throughout
the Parselmouth documentation and widely replicated in voice-analysis
tutorials, not tuned or guessed for this project.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# The 4 features this module never computes — see module docstring.
UNIMPLEMENTED_FEATURES = frozenset({"RPDE", "spread1", "spread2", "PPE"})

_MIN_DURATION_SECONDS = 0.5


class VoiceExtractionError(RuntimeError):
    """Raised when the audio can't be converted or analyzed at all (too
    short, silent, or corrupt) — never silently treated as a usable
    sample."""


@dataclass
class VoiceFeatures:
    values: dict[str, float | None]

    @property
    def missing_features(self) -> list[str]:
        return sorted(name for name, value in self.values.items() if value is None)


def convert_to_wav(input_path: Path, output_path: Path) -> None:
    """Transcodes whatever the browser recorded (webm/ogg/opus, typically)
    to a 44.1kHz mono WAV via ffmpeg. Raises VoiceExtractionError if ffmpeg
    fails or isn't installed — never falls back to guessing at the format."""
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(input_path),
                "-ar",
                "44100",
                "-ac",
                "1",
                str(output_path),
            ],
            capture_output=True,
            timeout=60,
        )
    except FileNotFoundError as exc:
        raise VoiceExtractionError(
            "ffmpeg is not installed in this environment — see backend/Dockerfile."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise VoiceExtractionError("Audio conversion timed out.") from exc

    if result.returncode != 0 or not output_path.exists():
        stderr = result.stderr.decode("utf-8", errors="replace")[-500:]
        raise VoiceExtractionError(f"Could not convert the uploaded audio to WAV: {stderr}")


def extract_features(wav_path: Path) -> VoiceFeatures:
    """Pure analysis of an existing WAV file — no subprocess, no network.
    Raises VoiceExtractionError if the recording is too short or otherwise
    unanalyzable."""
    import parselmouth
    from parselmouth.praat import call

    sound = parselmouth.Sound(str(wav_path))
    if sound.duration < _MIN_DURATION_SECONDS:
        raise VoiceExtractionError(
            f"Recording is only {sound.duration:.2f}s — at least {_MIN_DURATION_SECONDS}s is needed."
        )

    values: dict[str, float | None] = {name: None for name in UNIMPLEMENTED_FEATURES}

    pitch = sound.to_pitch()
    point_process = call([sound, pitch], "To PointProcess (cc)")

    f0_mean = call(pitch, "Get mean", 0, 0, "Hertz")
    f0_min = call(pitch, "Get minimum", 0, 0, "Hertz", "Parabolic")
    f0_max = call(pitch, "Get maximum", 0, 0, "Hertz", "Parabolic")

    jitter_local = call(point_process, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
    jitter_local_absolute = call(point_process, "Get jitter (local, absolute)", 0, 0, 0.0001, 0.02, 1.3)
    jitter_rap = call(point_process, "Get jitter (rap)", 0, 0, 0.0001, 0.02, 1.3)
    jitter_ppq5 = call(point_process, "Get jitter (ppq5)", 0, 0, 0.0001, 0.02, 1.3)

    harmonicity = call(sound, "To Harmonicity (cc)", 0.01, 75, 0.1, 1.0)
    shimmer_local = call([sound, point_process], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    shimmer_local_db = call([sound, point_process], "Get shimmer (local_dB)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    shimmer_apq3 = call([sound, point_process], "Get shimmer (apq3)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    shimmer_apq5 = call([sound, point_process], "Get shimmer (apq5)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    shimmer_apq11 = call([sound, point_process], "Get shimmer (apq11)", 0, 0, 0.0001, 0.02, 1.3, 1.6)

    hnr = call(harmonicity, "Get mean", 0, 0)
    # NHR is the (linear) noise-to-harmonics ratio, the inverse relationship
    # of HNR expressed in dB: HNR(dB) = 10*log10(H/N) => N/H = 10^(-HNR/10).
    nhr = 10 ** (-hnr / 10) if _is_finite(hnr) else None

    values.update(
        {
            "MDVP:Fo(Hz)": _safe(f0_mean),
            "MDVP:Fhi(Hz)": _safe(f0_max),
            "MDVP:Flo(Hz)": _safe(f0_min),
            "MDVP:Jitter(%)": _safe(jitter_local),
            "MDVP:Jitter(Abs)": _safe(jitter_local_absolute),
            "MDVP:RAP": _safe(jitter_rap),
            "MDVP:PPQ": _safe(jitter_ppq5),
            "Jitter:DDP": _safe(jitter_rap, scale=3),
            "MDVP:Shimmer": _safe(shimmer_local),
            "MDVP:Shimmer(dB)": _safe(shimmer_local_db),
            "Shimmer:APQ3": _safe(shimmer_apq3),
            "Shimmer:APQ5": _safe(shimmer_apq5),
            "MDVP:APQ": _safe(shimmer_apq11),
            "Shimmer:DDA": _safe(shimmer_apq3, scale=3),
            "NHR": nhr,
            "HNR": _safe(hnr),
        }
    )

    # DFA / D2: applied to the raw waveform via `nolds` — a best-effort use
    # of a general nonlinear-dynamics library, not a validated reproduction
    # of Little et al.'s original bespoke algorithm/parameters.
    try:
        import nolds

        samples = np.asarray(sound.values[0], dtype=np.float64)
        dfa_window = samples[: min(len(samples), 44100 * 3)]  # a few seconds is enough for DFA
        values["DFA"] = _safe(nolds.dfa(dfa_window))

        # nolds.corr_dim is O(n^2) — at 44.1kHz, a few seconds of raw
        # samples (>100k points) would take minutes. Downsampling to a few
        # thousand points before correlation-dimension estimation is a
        # standard, legitimate step in nonlinear time-series analysis (the
        # dimension estimate depends on having a well-sampled trajectory,
        # not on retaining every original audio sample) — not a fabrication
        # of the result, just keeping the computation tractable.
        target_points = 3000
        stride = max(1, len(dfa_window) // target_points)
        values["D2"] = _safe(nolds.corr_dim(dfa_window[::stride], emb_dim=10))
    except Exception:
        # Nonlinear-dynamics estimation can fail to converge on some
        # signals (e.g. near-silent recordings) — leave missing rather than
        # fail the whole extraction over 2 of 22 features.
        values.setdefault("DFA", None)
        values.setdefault("D2", None)

    return VoiceFeatures(values=values)


def _is_finite(value: float | None) -> bool:
    return value is not None and np.isfinite(value)


def _safe(value: float | None, scale: float = 1.0) -> float | None:
    if not _is_finite(value):
        return None
    return float(value) * scale
