# made by murari ambati
"""API v1 router — aggregates all endpoint modules."""

from fastapi import APIRouter

from backend.app.api.v1.endpoints import (
    causal_analysis,
    clinical_reports,
    dicom_ingest,
    federated,
    fhir_gateway,
    imaging,
    patients,
    policy_simulation,
    population_explorer,
    risk_assessment,
    screening_routes,
)

api_router = APIRouter()

api_router.include_router(patients.router, prefix="/patients", tags=["patients"])
api_router.include_router(screening_routes.router, prefix="/routes", tags=["screening-routes"])
api_router.include_router(risk_assessment.router, prefix="/risk", tags=["risk-assessment"])
api_router.include_router(policy_simulation.router, prefix="/simulation", tags=["simulation"])
api_router.include_router(imaging.router, prefix="/imaging", tags=["imaging"])
api_router.include_router(population_explorer.router, prefix="/population", tags=["population"])
api_router.include_router(fhir_gateway.router, prefix="/fhir", tags=["fhir"])
api_router.include_router(dicom_ingest.router, prefix="/dicom", tags=["dicom"])
api_router.include_router(clinical_reports.router, prefix="/reports", tags=["clinical-reports"])
api_router.include_router(causal_analysis.router, prefix="/causal", tags=["causal"])
api_router.include_router(federated.router, prefix="/federated", tags=["federated"])
