# made by murari ambati
"""Tests for benefit-harm service."""

from backend.app.services.benefit_harm import BenefitHarmService


def test_pareto_frontier():
    service = BenefitHarmService(db=None)
    routes = [
        {"detection_opportunity": 0.8, "false_positive_rate": 0.1, "benign_biopsy_rate": 0.05, "exam_burden": 0.5, "advanced_cancer_risk": 0.1},
        {"detection_opportunity": 0.7, "false_positive_rate": 0.05, "benign_biopsy_rate": 0.03, "exam_burden": 0.3, "advanced_cancer_risk": 0.15},
    ]
    result = service.compute_frontier(routes)
    assert len(result["frontier"]) >= 1


def test_utility_computation():
    service = BenefitHarmService(db=None)
    bh = {"detection_opportunity": 0.8, "advanced_cancer_risk": 0.1, "false_positive_rate": 0.1, "benign_biopsy_rate": 0.05, "exam_burden": 0.3, "access_fit": 0.9}
    utility = service.compute_utility(bh)
    assert isinstance(utility, float)
