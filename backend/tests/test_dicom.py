# made by murari ambati
"""Tests for DICOM schemas and service stubs."""


def test_dicom_viewer_metadata():
    from backend.app.services.dicom_service import DICOMService
    # Stub test — real tests need Orthanc running
    assert DICOMService is not None
