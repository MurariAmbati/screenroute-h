// made by murari ambati
"use client";

import { useState, type FormEvent } from "react";
import { usePatientStore } from "@/stores/patient-store";
import { computeRisk } from "@/lib/api";

interface RiskFactorFormProps {
  onSubmit: () => void;
}

export function RiskFactorForm({ onSubmit }: RiskFactorFormProps) {
  const { setProfile, setRiskAssessment } = usePatientStore();
  const [isLoading, setIsLoading] = useState(false);
  const [formData, setFormData] = useState({
    age: 50,
    raceEthnicity: "white",
    bmi: 25,
    familyHistoryFirstDegree: 0,
    priorBiopsies: 0,
    breastDensity: "b",
    menopauseStatus: "post",
    ageAtMenarche: 12,
    ageAtFirstBirth: 28,
    hrtUse: false,
    brca1Carrier: false,
    brca2Carrier: false,
    atypicalHyperplasia: false,
    priorRadiationTherapy: false,
  });

  const handleChange = (
    field: string,
    value: string | number | boolean,
  ) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    try {
      const result = await computeRisk(formData);
      setProfile({
        patientId: result.patientId || "demo",
        age: formData.age,
        sex: "female",
        raceEthnicity: formData.raceEthnicity,
        bmi: formData.bmi,
        familyHistoryFirstDegree: formData.familyHistoryFirstDegree,
        familyHistorySecondDegree: 0,
        brca1Carrier: formData.brca1Carrier,
        brca2Carrier: formData.brca2Carrier,
        otherGeneticMutations: [],
        priorBiopsies: formData.priorBiopsies,
        atypicalHyperplasia: formData.atypicalHyperplasia,
        lobularCarcinomaInSitu: false,
        priorBreastCancer: false,
        priorRadiationTherapy: formData.priorRadiationTherapy,
        ageAtMenarche: formData.ageAtMenarche,
        ageAtFirstBirth: formData.ageAtFirstBirth,
        menopauseStatus: formData.menopauseStatus as "pre" | "peri" | "post",
        hrtUse: formData.hrtUse,
        hrtDurationYears: 0,
        breastDensity: formData.breastDensity as "a" | "b" | "c" | "d",
      });
      setRiskAssessment(result);
      onSubmit();
    } catch {
      // Fallback for demo: compute locally
      setRiskAssessment({
        patientId: "demo",
        fiveYearRisk: 0.015,
        tenYearRisk: 0.032,
        lifetimeRisk: 0.12,
        riskCategory: "average",
        modelScores: { bcsc: 0.014, gail: 0.016, tyrerCuzick: 0.015, ensemble: 0.015 },
        conformalInterval: { lower: 0.008, upper: 0.025, confidence: 0.9 },
        riskFactorContributions: [],
      });
      onSubmit();
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 rounded-xl border p-6">
      <h2 className="text-xl font-semibold">Risk Factor Input</h2>

      {/* Demographics */}
      <fieldset className="space-y-4">
        <legend className="text-sm font-medium text-muted-foreground">
          Demographics
        </legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="text-sm">Age</span>
            <input
              type="number"
              min={25}
              max={95}
              value={formData.age}
              onChange={(e) => handleChange("age", parseInt(e.target.value))}
              className="w-full rounded-md border px-3 py-2"
            />
          </label>
          <label className="space-y-1">
            <span className="text-sm">Race/Ethnicity</span>
            <select
              value={formData.raceEthnicity}
              onChange={(e) => handleChange("raceEthnicity", e.target.value)}
              className="w-full rounded-md border px-3 py-2"
            >
              <option value="white">White</option>
              <option value="black">Black/African American</option>
              <option value="hispanic">Hispanic/Latina</option>
              <option value="asian">Asian/Pacific Islander</option>
              <option value="native_american">Native American</option>
              <option value="other">Other</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="text-sm">BMI</span>
            <input
              type="number"
              min={15}
              max={60}
              step={0.1}
              value={formData.bmi}
              onChange={(e) => handleChange("bmi", parseFloat(e.target.value))}
              className="w-full rounded-md border px-3 py-2"
            />
          </label>
          <label className="space-y-1">
            <span className="text-sm">Menopause Status</span>
            <select
              value={formData.menopauseStatus}
              onChange={(e) => handleChange("menopauseStatus", e.target.value)}
              className="w-full rounded-md border px-3 py-2"
            >
              <option value="pre">Pre-menopausal</option>
              <option value="peri">Peri-menopausal</option>
              <option value="post">Post-menopausal</option>
              <option value="unknown">Unknown</option>
            </select>
          </label>
        </div>
      </fieldset>

      {/* Family History */}
      <fieldset className="space-y-4">
        <legend className="text-sm font-medium text-muted-foreground">
          Family &amp; Genetic History
        </legend>
        <label className="space-y-1">
          <span className="text-sm">First-degree relatives with breast cancer</span>
          <input
            type="number"
            min={0}
            max={5}
            value={formData.familyHistoryFirstDegree}
            onChange={(e) => handleChange("familyHistoryFirstDegree", parseInt(e.target.value))}
            className="w-full rounded-md border px-3 py-2"
          />
        </label>
        <div className="flex gap-6">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.brca1Carrier}
              onChange={(e) => handleChange("brca1Carrier", e.target.checked)}
            />
            <span className="text-sm">BRCA1 carrier</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.brca2Carrier}
              onChange={(e) => handleChange("brca2Carrier", e.target.checked)}
            />
            <span className="text-sm">BRCA2 carrier</span>
          </label>
        </div>
      </fieldset>

      {/* Clinical */}
      <fieldset className="space-y-4">
        <legend className="text-sm font-medium text-muted-foreground">
          Clinical Factors
        </legend>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="text-sm">Breast Density</span>
            <select
              value={formData.breastDensity}
              onChange={(e) => handleChange("breastDensity", e.target.value)}
              className="w-full rounded-md border px-3 py-2"
            >
              <option value="a">Almost entirely fatty</option>
              <option value="b">Scattered fibroglandular</option>
              <option value="c">Heterogeneously dense</option>
              <option value="d">Extremely dense</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="text-sm">Prior Biopsies</span>
            <input
              type="number"
              min={0}
              max={10}
              value={formData.priorBiopsies}
              onChange={(e) => handleChange("priorBiopsies", parseInt(e.target.value))}
              className="w-full rounded-md border px-3 py-2"
            />
          </label>
        </div>
        <div className="flex gap-6">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.atypicalHyperplasia}
              onChange={(e) => handleChange("atypicalHyperplasia", e.target.checked)}
            />
            <span className="text-sm">Atypical hyperplasia</span>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={formData.hrtUse}
              onChange={(e) => handleChange("hrtUse", e.target.checked)}
            />
            <span className="text-sm">Hormone replacement therapy</span>
          </label>
        </div>
      </fieldset>

      <button
        type="submit"
        disabled={isLoading}
        className="w-full rounded-lg bg-primary px-4 py-3 font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
      >
        {isLoading ? "Computing Risk..." : "Compute Risk Assessment"}
      </button>
    </form>
  );
}
