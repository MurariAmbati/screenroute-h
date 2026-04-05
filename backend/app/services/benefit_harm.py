# made by murari ambati
"""Benefit-harm analysis service."""

from sqlalchemy.orm import Session


class BenefitHarmService:
    def __init__(self, db: Session):
        self.db = db

    def compute_frontier(self, routes: list[dict]) -> dict:
        """Compute the Pareto frontier across candidate routes.

        Each route has a multi-dimensional benefit-harm profile.
        Returns the set of non-dominated routes.
        """
        # Objectives to maximize
        benefit_keys = ["detection_opportunity"]
        # Objectives to minimize
        harm_keys = ["false_positive_rate", "benign_biopsy_rate", "exam_burden", "advanced_cancer_risk"]

        frontier = []
        for i, route in enumerate(routes):
            dominated = False
            for j, other in enumerate(routes):
                if i == j:
                    continue
                better_on_all = all(
                    other.get(k, 0) >= route.get(k, 0) for k in benefit_keys
                ) and all(
                    other.get(k, 1) <= route.get(k, 1) for k in harm_keys
                )
                strictly_better = any(
                    other.get(k, 0) > route.get(k, 0) for k in benefit_keys
                ) or any(
                    other.get(k, 1) < route.get(k, 1) for k in harm_keys
                )
                if better_on_all and strictly_better:
                    dominated = True
                    break
            if not dominated:
                frontier.append(route)
        return {"frontier": frontier, "dominated_count": len(routes) - len(frontier)}

    def compute_utility(self, benefit_harm: dict, weights: dict | None = None) -> float:
        """Multi-attribute utility aggregation."""
        default_weights = {
            "detection_opportunity": 0.35,
            "advanced_cancer_risk": -0.25,
            "false_positive_rate": -0.15,
            "benign_biopsy_rate": -0.10,
            "exam_burden": -0.05,
            "access_fit": 0.10,
        }
        w = weights or default_weights
        return sum(benefit_harm.get(k, 0) * v for k, v in w.items())
