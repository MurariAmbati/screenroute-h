# made by murari ambati
#!/usr/bin/env python3
"""
Export FHIR resources for a patient or cohort.

Usage:
    python scripts/export_fhir.py --patient DEMO-001
    python scripts/export_fhir.py --all --output fhir_bundle.json
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def export_patient_fhir(patient_id: str, fhir_url: str) -> dict:
    """Export all FHIR resources for a patient."""
    from clinical.fhir.client import FHIRClient

    client = FHIRClient(base_url=fhir_url)

    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [],
    }

    # Fetch Patient resource
    patient = await client.read("Patient", patient_id)
    if patient:
        bundle["entry"].append({"resource": patient})

    # Fetch related resources
    for resource_type in ["Observation", "DiagnosticReport", "ImagingStudy", "RiskAssessment"]:
        results = await client.search(resource_type, {"patient": patient_id})
        for r in results:
            bundle["entry"].append({"resource": r})

    await client.close()

    bundle["total"] = len(bundle["entry"])
    return bundle


def main():
    parser = argparse.ArgumentParser(description="Export FHIR resources")
    parser.add_argument("--patient", help="Patient ID to export")
    parser.add_argument("--all", action="store_true", help="Export all patients")
    parser.add_argument("--fhir-url", default="http://localhost:8080/fhir")
    parser.add_argument("--output", type=Path, default=Path("fhir_export.json"))
    args = parser.parse_args()

    if args.patient:
        bundle = asyncio.run(export_patient_fhir(args.patient, args.fhir_url))
        with open(args.output, "w") as f:
            json.dump(bundle, f, indent=2)
        print(f"Exported {bundle['total']} resources to {args.output}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
