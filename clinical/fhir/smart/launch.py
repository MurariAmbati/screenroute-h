# made by murari ambati
"""SMART on FHIR launch sequence for EHR integration.

Implements the SMART App Launch Framework (v2.0) for launching ScreenRoute
from within an EHR. Receives launch context (patient, encounter, practitioner)
and exchanges authorization codes for access tokens.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode
import secrets

import httpx
from pydantic import BaseModel


class SMARTConfig(BaseModel):
    """SMART on FHIR app configuration."""
    client_id: str
    client_secret: str | None = None  # Confidential apps only
    redirect_uri: str = "http://localhost:3000/callback"
    scopes: list[str] = [
        "launch",
        "patient/Patient.read",
        "patient/Observation.read",
        "patient/DiagnosticReport.read",
        "patient/RiskAssessment.write",
        "patient/CarePlan.write",
        "patient/ImagingStudy.read",
        "openid",
        "fhirUser",
    ]


@dataclass
class LaunchContext:
    """Parsed SMART launch context."""
    patient_id: str
    encounter_id: str | None = None
    practitioner_id: str | None = None
    fhir_base_url: str = ""
    access_token: str = ""
    token_type: str = "Bearer"
    expires_in: int = 3600
    scope: str = ""
    id_token: str | None = None


class SMARTLauncher:
    """Manages the SMART on FHIR launch workflow.

    Flow:
    1. EHR redirects to ScreenRoute with `launch` and `iss` params
    2. ScreenRoute discovers auth/token endpoints from `.well-known/smart-configuration`
    3. Redirect user to auth endpoint
    4. Exchange auth code for access token
    5. Extract launch context (patient_id, encounter_id, etc.)
    """

    def __init__(self, config: SMARTConfig):
        self.config = config
        self._state_store: dict[str, str] = {}

    async def discover_endpoints(self, iss: str) -> dict[str, str]:
        """Discover SMART endpoints from the FHIR server."""
        async with httpx.AsyncClient(timeout=15.0) as client:
            # Try .well-known/smart-configuration first
            url = f"{iss.rstrip('/')}/.well-known/smart-configuration"
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "authorization_endpoint": data["authorization_endpoint"],
                    "token_endpoint": data["token_endpoint"],
                }

            # Fallback: conformance statement
            resp = await client.get(f"{iss.rstrip('/')}/metadata")
            resp.raise_for_status()
            metadata = resp.json()

            for rest in metadata.get("rest", []):
                for ext in rest.get("security", {}).get("extension", []):
                    if ext.get("url", "").endswith("oauth-uris"):
                        endpoints = {}
                        for sub in ext.get("extension", []):
                            endpoints[sub["url"]] = sub["valueUri"]
                        return endpoints

            raise ValueError("Could not discover SMART endpoints")

    def build_authorization_url(
        self,
        authorization_endpoint: str,
        launch_token: str,
        iss: str,
    ) -> str:
        """Build the SMART authorization redirect URL."""
        state = secrets.token_urlsafe(32)
        self._state_store[state] = iss

        params = {
            "response_type": "code",
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "state": state,
            "aud": iss,
            "launch": launch_token,
        }
        return f"{authorization_endpoint}?{urlencode(params)}"

    async def exchange_code(
        self,
        token_endpoint: str,
        code: str,
        state: str,
    ) -> LaunchContext:
        """Exchange authorization code for access token and launch context."""
        if state not in self._state_store:
            raise ValueError("Invalid state parameter")

        iss = self._state_store.pop(state)

        token_data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self.config.redirect_uri,
            "client_id": self.config.client_id,
        }
        if self.config.client_secret:
            token_data["client_secret"] = self.config.client_secret

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(token_endpoint, data=token_data)
            resp.raise_for_status()
            token_response = resp.json()

        return LaunchContext(
            patient_id=token_response.get("patient", ""),
            encounter_id=token_response.get("encounter"),
            fhir_base_url=iss,
            access_token=token_response["access_token"],
            token_type=token_response.get("token_type", "Bearer"),
            expires_in=token_response.get("expires_in", 3600),
            scope=token_response.get("scope", ""),
            id_token=token_response.get("id_token"),
        )
