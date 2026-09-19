"""Abstract Base Class for Dataset Adapters.

Provides a unified interface for datasets (e.g. CBC, Diabetes, Liver, Thyroid, and future datasets).
Any new dataset can be integrated by extending BaseDatasetAdapter and registering with DatasetRegistry.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pathlib import Path


class BaseDatasetAdapter(ABC):

    @property
    @abstractmethod
    def dataset_name(self) -> str:
        """Name identifying the dataset/condition (e.g. 'cbc', 'diabetes', 'liver', 'thyroid')."""
        pass

    @property
    @abstractmethod
    def dataset_csv_path(self) -> Path:
        """Path to the dataset CSV file."""
        pass

    @abstractmethod
    def extract_features(self, raw_input: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and normalize clinical features from raw patient input."""
        pass

    @abstractmethod
    def predict(self, raw_input: Dict[str, Any]) -> Dict[str, Any]:
        """Run ML inference for this dataset.
        
        Returns a dict containing:
        - dataset_name: str
        - predicted_class: str
        - probability: float
        - confidence_label: str
        - is_positive: bool
        - shap_attributions: Optional[Dict[str, float]]
        """
        pass
