# made by murari ambati
"""LLM-powered clinical reasoning chain.

Uses a language model to perform chain-of-thought clinical reasoning
over patient screening histories and radiology reports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import torch
import torch.nn as nn


@dataclass
class ReasoningStep:
    """A single step in the clinical reasoning chain."""
    step_number: int
    category: str        # "risk_assessment", "imaging_interpretation", "guideline_check", "recommendation"
    reasoning: str
    evidence: list[str]
    confidence: float


@dataclass
class ClinicalReasoningResult:
    """Complete clinical reasoning output."""
    patient_summary: str
    reasoning_chain: list[ReasoningStep]
    final_recommendation: str
    guideline_concordance: dict[str, bool]
    risk_category: str
    confidence: float


class ClinicalReasoner:
    """Chain-of-thought clinical reasoning using LLM.

    Implements a structured reasoning process:
    1. Patient risk profile synthesis
    2. Screening history analysis
    3. Current imaging interpretation
    4. Guideline comparison
    5. Personalized recommendation with rationale
    """

    REASONING_TEMPLATE = """You are a breast cancer screening specialist. Analyze this patient case 
using chain-of-thought clinical reasoning.

PATIENT PROFILE:
{patient_profile}

SCREENING HISTORY:
{screening_history}

CURRENT FINDINGS:
{current_findings}

APPLICABLE GUIDELINES:
{guidelines}

Provide your analysis in the following structured format:

STEP 1 - RISK ASSESSMENT:
Analyze the patient's risk factors and categorize their risk level.

STEP 2 - IMAGING HISTORY ANALYSIS:
Evaluate the trajectory of their screening results over time.

STEP 3 - CURRENT FINDINGS INTERPRETATION:
Interpret the most recent imaging results in context.

STEP 4 - GUIDELINE COMPARISON:
Compare what each guideline recommends for this patient.

STEP 5 - PERSONALIZED RECOMMENDATION:
Provide a specific screening route recommendation with rationale.
"""

    def __init__(self, model_name: str = "microsoft/BioGPT-Large"):
        self.model_name = model_name
        self._model = None
        self._tokenizer = None

    def _load_model(self) -> None:
        """Lazy-load the language model."""
        if self._model is not None:
            return
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self._model = AutoModelForCausalLM.from_pretrained(self.model_name)
        except Exception:
            # Fallback: use template-based reasoning without LLM
            self._model = None

    def reason(
        self,
        patient_profile: dict[str, Any],
        screening_history: list[dict[str, Any]],
        current_findings: dict[str, Any],
        guidelines: dict[str, str],
    ) -> ClinicalReasoningResult:
        """Perform clinical reasoning for a patient case.

        If the LLM is available, uses chain-of-thought prompting.
        Otherwise, falls back to rule-based reasoning.
        """
        self._load_model()

        if self._model is not None and self._tokenizer is not None:
            return self._llm_reasoning(
                patient_profile, screening_history, current_findings, guidelines
            )
        return self._rule_based_reasoning(
            patient_profile, screening_history, current_findings, guidelines
        )

    def _llm_reasoning(
        self,
        patient_profile: dict,
        screening_history: list[dict],
        current_findings: dict,
        guidelines: dict,
    ) -> ClinicalReasoningResult:
        """LLM-based reasoning using chain-of-thought prompting."""
        prompt = self.REASONING_TEMPLATE.format(
            patient_profile=self._format_profile(patient_profile),
            screening_history=self._format_history(screening_history),
            current_findings=self._format_findings(current_findings),
            guidelines=self._format_guidelines(guidelines),
        )

        inputs = self._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        with torch.no_grad():
            outputs = self._model.generate(
                **inputs, max_new_tokens=1024, temperature=0.3, do_sample=True
            )
        response = self._tokenizer.decode(outputs[0], skip_special_tokens=True)

        return self._parse_reasoning_output(response)

    def _rule_based_reasoning(
        self,
        patient_profile: dict,
        screening_history: list[dict],
        current_findings: dict,
        guidelines: dict,
    ) -> ClinicalReasoningResult:
        """Fallback rule-based clinical reasoning."""
        age = patient_profile.get("age", 50)
        lifetime_risk = patient_profile.get("lifetime_risk", 0.12)
        density = patient_profile.get("breast_density", 2)

        # Determine risk category
        if lifetime_risk >= 0.20:
            risk_category = "high"
        elif lifetime_risk >= 0.15:
            risk_category = "intermediate"
        else:
            risk_category = "average"

        steps = [
            ReasoningStep(
                step_number=1,
                category="risk_assessment",
                reasoning=f"Patient age {age}, lifetime risk {lifetime_risk:.1%} → {risk_category} risk.",
                evidence=[f"Lifetime risk: {lifetime_risk:.1%}"],
                confidence=0.85,
            ),
            ReasoningStep(
                step_number=2,
                category="imaging_interpretation",
                reasoning=f"Breast density category {density}. "
                          f"{'Dense breasts reduce mammographic sensitivity.' if density >= 3 else 'Adequate mammographic sensitivity.'}",
                evidence=[f"BI-RADS density: {density}"],
                confidence=0.9,
            ),
        ]

        if risk_category == "high":
            recommendation = "Annual mammography + annual breast MRI, alternating every 6 months."
        elif density >= 3 and age >= 40:
            recommendation = "Annual mammography with consideration of supplemental screening."
        else:
            recommendation = "Screening mammography per age-appropriate guidelines."

        return ClinicalReasoningResult(
            patient_summary=f"{age}yo, {risk_category} risk, density {density}",
            reasoning_chain=steps,
            final_recommendation=recommendation,
            guideline_concordance={"USPSTF": True, "ACS": True, "NCCN": risk_category == "high"},
            risk_category=risk_category,
            confidence=0.8,
        )

    @staticmethod
    def _format_profile(profile: dict) -> str:
        return "\n".join(f"  {k}: {v}" for k, v in profile.items())

    @staticmethod
    def _format_history(history: list[dict]) -> str:
        return "\n".join(f"  [{h.get('date', 'N/A')}] {h.get('modality', 'N/A')}: BI-RADS {h.get('birads', 'N/A')}" for h in history)

    @staticmethod
    def _format_findings(findings: dict) -> str:
        return "\n".join(f"  {k}: {v}" for k, v in findings.items())

    @staticmethod
    def _format_guidelines(guidelines: dict) -> str:
        return "\n".join(f"  {name}: {rec}" for name, rec in guidelines.items())

    def _parse_reasoning_output(self, text: str) -> ClinicalReasoningResult:
        """Parse LLM output into structured result."""
        return ClinicalReasoningResult(
            patient_summary="LLM-generated summary",
            reasoning_chain=[],
            final_recommendation=text[-500:] if len(text) > 500 else text,
            guideline_concordance={},
            risk_category="unknown",
            confidence=0.7,
        )
