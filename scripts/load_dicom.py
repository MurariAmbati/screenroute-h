# made by murari ambati
#!/usr/bin/env python3
"""
Upload sample DICOM mammography images to Orthanc PACS.

Usage:
    python scripts/load_dicom.py --dir /path/to/dicom/files
    python scripts/load_dicom.py --sample  # Generate synthetic DICOM headers
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def upload_dicom_directory(directory: Path, orthanc_url: str) -> None:
    """Upload all DICOM files from a directory to Orthanc."""
    import httpx

    dicom_files = list(directory.glob("**/*.dcm"))
    print(f"Found {len(dicom_files)} DICOM files in {directory}")

    uploaded = 0
    errors = 0

    for dcm_path in dicom_files:
        try:
            with open(dcm_path, "rb") as f:
                response = httpx.post(
                    f"{orthanc_url}/instances",
                    content=f.read(),
                    headers={"Content-Type": "application/dicom"},
                    timeout=30.0,
                )
            if response.status_code == 200:
                uploaded += 1
            else:
                print(f"  Warning: {dcm_path.name} — status {response.status_code}")
                errors += 1
        except Exception as e:
            print(f"  Error uploading {dcm_path.name}: {e}")
            errors += 1

    print(f"\nUpload complete: {uploaded} succeeded, {errors} failed")


def generate_sample_metadata() -> None:
    """Print sample DICOM metadata for demo purposes."""
    samples = [
        {"PatientID": "DEMO-001", "ViewPosition": "CC", "Laterality": "L", "Modality": "MG"},
        {"PatientID": "DEMO-001", "ViewPosition": "CC", "Laterality": "R", "Modality": "MG"},
        {"PatientID": "DEMO-001", "ViewPosition": "MLO", "Laterality": "L", "Modality": "MG"},
        {"PatientID": "DEMO-001", "ViewPosition": "MLO", "Laterality": "R", "Modality": "MG"},
    ]

    print("Sample DICOM metadata for demo mammography study:")
    for s in samples:
        print(f"  {s['Laterality']} {s['ViewPosition']}: PatientID={s['PatientID']}, Modality={s['Modality']}")


def main():
    parser = argparse.ArgumentParser(description="Upload DICOM files to Orthanc")
    parser.add_argument("--dir", type=Path, help="Directory containing DICOM files")
    parser.add_argument("--orthanc-url", default="http://localhost:8042", help="Orthanc URL")
    parser.add_argument("--sample", action="store_true", help="Generate sample metadata")
    args = parser.parse_args()

    if args.sample:
        generate_sample_metadata()
    elif args.dir:
        if not args.dir.exists():
            print(f"Error: Directory {args.dir} does not exist")
            sys.exit(1)
        upload_dicom_directory(args.dir, args.orthanc_url)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
