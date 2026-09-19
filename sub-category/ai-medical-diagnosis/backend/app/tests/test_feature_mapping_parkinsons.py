"""The parkinsons feature-mapping layer (docs/07-data-dictionary.md).
Unlike heart_disease/diabetes, this just re-keys an already-extracted
dict (computed once at voice-sample upload time) rather than deriving
values from symptoms/profile/lab entries."""
from app.ml.inference.feature_mapping_parkinsons import build_feature_vector
from app.ml.inference.voice_feature_extraction import UNIMPLEMENTED_FEATURES
from app.ml.preprocessing.pipeline_parkinsons import FEATURE_COLUMNS
from app.models.voice_sample import VoiceSample


def test_no_voice_sample_yields_all_features_missing():
    vector = build_feature_vector(None)
    assert vector.completeness == 0.0
    assert set(vector.missing_features) == set(FEATURE_COLUMNS)


def test_extracted_features_map_through_directly():
    stored = {name: 1.0 for name in FEATURE_COLUMNS if name not in UNIMPLEMENTED_FEATURES}
    for name in UNIMPLEMENTED_FEATURES:
        stored[name] = None
    sample = VoiceSample(
        extracted_features=stored,
        missing_features=sorted(UNIMPLEMENTED_FEATURES),
        validation_status="valid",
    )

    vector = build_feature_vector(sample)

    assert vector.values["MDVP:Fo(Hz)"] == 1.0
    assert vector.values["RPDE"] is None
    assert set(vector.missing_features) == set(UNIMPLEMENTED_FEATURES)
    assert vector.completeness == (len(FEATURE_COLUMNS) - len(UNIMPLEMENTED_FEATURES)) / len(FEATURE_COLUMNS)


def test_feature_absent_from_stored_dict_is_treated_as_missing():
    """Defensive: even if extracted_features somehow lacks a key entirely
    (rather than storing it as null), build_feature_vector must not crash
    or silently invent a value — dict.get() returns None either way."""
    sample = VoiceSample(extracted_features={"MDVP:Fo(Hz)": 150.0}, missing_features=[], validation_status="valid")
    vector = build_feature_vector(sample)
    assert vector.values["MDVP:Fo(Hz)"] == 150.0
    assert vector.values["HNR"] is None
