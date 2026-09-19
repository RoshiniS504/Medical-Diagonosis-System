"""Dataset Adapter Registry.

Maintains a registry of dataset adapters for medical conditions and lab panels.
Allows dynamic registration of new dataset adapters (e.g. for future CSV datasets).
"""
from pathlib import Path
from typing import Dict, List, Optional, Type
from app.ml.adapters.base_adapter import BaseDatasetAdapter
from app.ml.inference import feature_mapping_cbc, feature_mapping_diabetes, feature_mapping_liver, feature_mapping_thyroid
from app.ml.inference import predict as ml_predict
from app.services import confidence_service, shap_service

BASE_DATASETS_DIR = Path(__file__).resolve().parent.parent / "datasets"


class StandardConditionAdapter(BaseDatasetAdapter):
    """Generic adapter for supported dataset conditions."""

    def __init__(self, name: str, csv_relative_path: str, feature_mapping_mod: any):
        self._name = name
        self._csv_path = BASE_DATASETS_DIR / csv_relative_path
        self._mapping = feature_mapping_mod

    @property
    def dataset_name(self) -> str:
        return self._name

    @property
    def dataset_csv_path(self) -> Path:
        return self._csv_path

    def extract_features(self, raw_input: Dict[str, any]) -> Dict[str, any]:
        feature_cols = self._mapping.FEATURE_COLUMNS
        values: Dict[str, any] = {col: None for col in feature_cols}
        
        for col in feature_cols:
            if col in raw_input and raw_input[col] is not None:
                values[col] = raw_input[col]
            else:
                # Try case-insensitive lookup
                match_val = next((v for k, v in raw_input.items() if k.lower() == col.lower() and v is not None), None)
                values[col] = match_val
        return values

    def predict(self, raw_input: Dict[str, any]) -> Dict[str, any]:
        values = self.extract_features(raw_input)
        feature_cols = self._mapping.FEATURE_COLUMNS
        
        predicted_class, class_probs = ml_predict.predict(self._name, feature_cols, values)
        
        # Calculate feature completeness
        available = sum(1 for c in feature_cols if values.get(c) is not None)
        completeness = available / len(feature_cols) if feature_cols else 1.0

        proba = float(class_probs.get(predicted_class, 0.5))
        confidence_label, uncertainty_state = confidence_service.classify(proba, completeness)

        is_positive = str(predicted_class).lower() not in ("negative", "healthy", "0", "normal")
        
        shap_values = None
        try:
            shap_resp = shap_service.generate_local_explanation(self._name, values)
            if shap_resp:
                shap_values = shap_resp.shap_values
        except Exception:
            shap_values = None

        return {
            "dataset_name": self._name,
            "predicted_class": predicted_class,
            "probability": proba,
            "class_probabilities": class_probs,
            "confidence_label": confidence_label,
            "uncertainty_state": uncertainty_state,
            "is_positive": is_positive,
            "shap_attributions": shap_values,
        }


class DatasetRegistry:
    """Central registry holding all dataset adapters."""

    _adapters: Dict[str, BaseDatasetAdapter] = {}

    @classmethod
    def register(cls, adapter: BaseDatasetAdapter) -> None:
        """Register a new dataset adapter."""
        cls._adapters[adapter.dataset_name.lower()] = adapter

    @classmethod
    def get(cls, dataset_name: str) -> Optional[BaseDatasetAdapter]:
        """Retrieve adapter by dataset name."""
        return cls._adapters.get(dataset_name.lower())

    @classmethod
    def list_datasets(cls) -> List[str]:
        """List all registered dataset names."""
        return list(cls._adapters.keys())


# Register default dataset adapters for existing project datasets
DatasetRegistry.register(StandardConditionAdapter("cbc", "cbc/diagnosed_cbc_data_v4.csv", feature_mapping_cbc))
DatasetRegistry.register(StandardConditionAdapter("diabetes", "diabetes/diabetes_prediction_dataset.csv", feature_mapping_diabetes))
DatasetRegistry.register(StandardConditionAdapter("liver", "liver/indian_liver_patient.csv", feature_mapping_liver))
DatasetRegistry.register(StandardConditionAdapter("thyroid", "thyroid/thyroidDF.csv", feature_mapping_thyroid))
