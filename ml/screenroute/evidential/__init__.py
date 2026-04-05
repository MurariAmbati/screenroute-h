# made by murari ambati
"""Evidential deep learning with second-order uncertainty."""

from .evidential_classifier import (
    EvidentialScreeningClassifier,
    EvidentialLoss,
    EvidentialOODDetector,
    DirichletHead,
    decompose_uncertainty,
    UncertaintyEstimate,
)

__all__ = [
    "EvidentialScreeningClassifier",
    "EvidentialLoss",
    "EvidentialOODDetector",
    "DirichletHead",
    "decompose_uncertainty",
    "UncertaintyEstimate",
]
