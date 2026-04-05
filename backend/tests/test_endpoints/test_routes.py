# made by murari ambati
"""Tests for route comparison endpoints."""


def test_route_schemas_importable():
    from backend.app.api.v1.schemas.route import RouteComparisonRequest, CandidateRoute
    assert RouteComparisonRequest is not None
    assert CandidateRoute is not None
