// made by murari ambati
"use client";

import React, { useState } from "react";
import { Check } from "lucide-react";
import { AIInsightsPanel } from "@/components/ai-insights-panel";

interface OnboardingStep {
  id: number;
  title: string;
  description: string;
}

const STEPS: OnboardingStep[] = [
  { id: 1, title: "Demographics", description: "Basic patient information" },
  { id: 2, title: "Medical History", description: "Relevant medical history" },
  { id: 3, title: "Family History", description: "Cancer family history" },
  { id: 4, title: "Genetic Testing", description: "Genetic test results" },
  { id: 5, title: "Screening History", description: "Prior screenings" },
  { id: 6, title: "Preferences", description: "Screening preferences" },
  { id: 7, title: "Consent", description: "Data use consent" },
  { id: 8, title: "Review", description: "Review and confirm" },
];

export default function PatientOnboardingPage() {
  const [currentStep, setCurrentStep] = useState(1);
  const [formData, setFormData] = useState({
    // Demographics
    firstName: "", lastName: "", dateOfBirth: "", sex: "female",
    raceEthnicity: "", zipCode: "",
    // Medical History
    breastDensity: "", priorBiopsies: 0, atypicalHyperplasia: false,
    lcis: false, hrtUse: "never", hrtDuration: 0,
    menarche: "", menopause: "", parity: 0, ageFirstBirth: "",
    bmi: "",
    // Family History
    firstDegreeRelatives: 0, secondDegreeRelatives: 0,
    relativeAgesAtDiagnosis: "",
    maleBreastCancer: false, ovarianCancer: false,
    // Genetic Testing
    geneticTestDone: false, brca1: "not_tested", brca2: "not_tested",
    otherMutations: "",
    // Screening History
    lastMammogramDate: "", lastMammogramResult: "",
    totalMammograms: 0, priorMRI: false,
    // Preferences
    preferredInterval: "guideline_recommended",
    decisionStyle: "collaborative",
    // Consent
    consentClinical: false, consentResearch: false,
    consentAI: false, consentGenomics: false,
  });

  const updateField = (field: string, value: any) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const nextStep = () => setCurrentStep(Math.min(currentStep + 1, STEPS.length));
  const prevStep = () => setCurrentStep(Math.max(currentStep - 1, 1));

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-2xl font-bold mb-2">Patient Onboarding</h1>
        <p className="text-gray-500 mb-6">Complete all steps to generate a personalized screening recommendation</p>

        {/* Step Progress */}
        <div className="flex items-center mb-8 overflow-x-auto">
          {STEPS.map((step) => (
            <div key={step.id} className="flex items-center">
              <div className={`flex items-center justify-center w-8 h-8 rounded-full text-sm font-medium ${
                step.id < currentStep ? "bg-green-500 text-white"
                  : step.id === currentStep ? "bg-blue-600 text-white"
                  : "bg-gray-200 text-gray-500"
              }`}>
                {step.id < currentStep ? <Check className="h-4 w-4" /> : step.id}
              </div>
              <span className={`ml-2 text-xs whitespace-nowrap ${step.id === currentStep ? "text-blue-600 font-medium" : "text-gray-400"}`}>
                {step.title}
              </span>
              {step.id < STEPS.length && <div className="w-8 h-0.5 mx-2 bg-gray-200" />}
            </div>
          ))}
        </div>

        {/* Step Content */}
        <div className="bg-white rounded-xl shadow p-6">
          {currentStep === 1 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Demographics</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">First Name</label>
                  <input type="text" className="w-full border rounded px-3 py-2" value={formData.firstName}
                    onChange={(e) => updateField("firstName", e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Last Name</label>
                  <input type="text" className="w-full border rounded px-3 py-2" value={formData.lastName}
                    onChange={(e) => updateField("lastName", e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Date of Birth</label>
                  <input type="date" className="w-full border rounded px-3 py-2" value={formData.dateOfBirth}
                    onChange={(e) => updateField("dateOfBirth", e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Sex</label>
                  <select className="w-full border rounded px-3 py-2" value={formData.sex}
                    onChange={(e) => updateField("sex", e.target.value)}>
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Race/Ethnicity</label>
                  <select className="w-full border rounded px-3 py-2" value={formData.raceEthnicity}
                    onChange={(e) => updateField("raceEthnicity", e.target.value)}>
                    <option value="">Select...</option>
                    <option value="white">White</option>
                    <option value="black">Black or African American</option>
                    <option value="hispanic">Hispanic or Latino</option>
                    <option value="asian">Asian</option>
                    <option value="native_american">American Indian/Alaska Native</option>
                    <option value="pacific_islander">Native Hawaiian/Pacific Islander</option>
                    <option value="multiracial">Multiracial</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">ZIP Code</label>
                  <input type="text" className="w-full border rounded px-3 py-2" value={formData.zipCode}
                    onChange={(e) => updateField("zipCode", e.target.value)} maxLength={5} />
                </div>
              </div>
            </div>
          )}

          {currentStep === 2 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Medical History</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Breast Density</label>
                  <select className="w-full border rounded px-3 py-2" value={formData.breastDensity}
                    onChange={(e) => updateField("breastDensity", e.target.value)}>
                    <option value="">Unknown</option>
                    <option value="a">A - Almost entirely fatty</option>
                    <option value="b">B - Scattered fibroglandular</option>
                    <option value="c">C - Heterogeneously dense</option>
                    <option value="d">D - Extremely dense</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Prior Breast Biopsies</label>
                  <input type="number" min="0" className="w-full border rounded px-3 py-2" value={formData.priorBiopsies}
                    onChange={(e) => updateField("priorBiopsies", parseInt(e.target.value))} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">BMI</label>
                  <input type="number" step="0.1" className="w-full border rounded px-3 py-2" value={formData.bmi}
                    onChange={(e) => updateField("bmi", e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Age at Menarche</label>
                  <input type="number" className="w-full border rounded px-3 py-2" value={formData.menarche}
                    onChange={(e) => updateField("menarche", e.target.value)} />
                </div>
                <div className="col-span-2 flex gap-6">
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={formData.atypicalHyperplasia}
                      onChange={(e) => updateField("atypicalHyperplasia", e.target.checked)} />
                    Atypical Hyperplasia
                  </label>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={formData.lcis}
                      onChange={(e) => updateField("lcis", e.target.checked)} />
                    Lobular Carcinoma in Situ
                  </label>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">HRT Use</label>
                  <select className="w-full border rounded px-3 py-2" value={formData.hrtUse}
                    onChange={(e) => updateField("hrtUse", e.target.value)}>
                    <option value="never">Never</option>
                    <option value="current">Current</option>
                    <option value="former">Former</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {currentStep === 3 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Family History</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">1st Degree Relatives with Breast Cancer</label>
                  <input type="number" min="0" className="w-full border rounded px-3 py-2" value={formData.firstDegreeRelatives}
                    onChange={(e) => updateField("firstDegreeRelatives", parseInt(e.target.value))} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">2nd Degree Relative with Breast Cancer</label>
                  <input type="number" min="0" className="w-full border rounded px-3 py-2" value={formData.secondDegreeRelatives}
                    onChange={(e) => updateField("secondDegreeRelatives", parseInt(e.target.value))} />
                </div>
                <div className="col-span-2 flex gap-6">
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={formData.maleBreastCancer}
                      onChange={(e) => updateField("maleBreastCancer", e.target.checked)} />
                    Male breast cancer in family
                  </label>
                  <label className="flex items-center gap-2">
                    <input type="checkbox" checked={formData.ovarianCancer}
                      onChange={(e) => updateField("ovarianCancer", e.target.checked)} />
                    Ovarian cancer in family
                  </label>
                </div>
              </div>
            </div>
          )}

          {currentStep === 4 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Genetic Testing</h3>
              <label className="flex items-center gap-2 mb-4">
                <input type="checkbox" checked={formData.geneticTestDone}
                  onChange={(e) => updateField("geneticTestDone", e.target.checked)} />
                Genetic testing has been performed
              </label>
              {formData.geneticTestDone && (
                <div className="grid grid-cols-2 gap-4">
                  {["brca1", "brca2"].map((gene) => (
                    <div key={gene}>
                      <label className="block text-sm font-medium mb-1">{gene.toUpperCase()} Status</label>
                      <select className="w-full border rounded px-3 py-2"
                        value={(formData as any)[gene]}
                        onChange={(e) => updateField(gene, e.target.value)}>
                        <option value="not_tested">Not Tested</option>
                        <option value="negative">Negative</option>
                        <option value="positive">Positive (Pathogenic)</option>
                        <option value="vus">VUS</option>
                      </select>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {currentStep === 5 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Screening History</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Last Mammogram Date</label>
                  <input type="date" className="w-full border rounded px-3 py-2" value={formData.lastMammogramDate}
                    onChange={(e) => updateField("lastMammogramDate", e.target.value)} />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Last Mammogram Result</label>
                  <select className="w-full border rounded px-3 py-2" value={formData.lastMammogramResult}
                    onChange={(e) => updateField("lastMammogramResult", e.target.value)}>
                    <option value="">N/A</option>
                    <option value="1">BI-RADS 1 - Negative</option>
                    <option value="2">BI-RADS 2 - Benign</option>
                    <option value="3">BI-RADS 3 - Probably Benign</option>
                    <option value="0">BI-RADS 0 - Incomplete</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Total Mammograms</label>
                  <input type="number" min="0" className="w-full border rounded px-3 py-2" value={formData.totalMammograms}
                    onChange={(e) => updateField("totalMammograms", parseInt(e.target.value))} />
                </div>
              </div>
            </div>
          )}

          {currentStep === 6 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Screening Preferences</h3>
              <div>
                <label className="block text-sm font-medium mb-1">Preferred Screening Interval</label>
                <select className="w-full border rounded px-3 py-2" value={formData.preferredInterval}
                  onChange={(e) => updateField("preferredInterval", e.target.value)}>
                  <option value="guideline_recommended">Follow Guideline Recommendation</option>
                  <option value="annual">Annual</option>
                  <option value="biennial">Biennial</option>
                  <option value="personalized">AI-Personalized</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">Decision-Making Style</label>
                <select className="w-full border rounded px-3 py-2" value={formData.decisionStyle}
                  onChange={(e) => updateField("decisionStyle", e.target.value)}>
                  <option value="autonomous">Autonomous (I decide)</option>
                  <option value="collaborative">Collaborative (shared with clinician)</option>
                  <option value="clinician_led">Clinician-Led (doctor recommends)</option>
                </select>
              </div>
            </div>
          )}

          {currentStep === 7 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Data Use Consent</h3>
              <p className="text-sm text-gray-500">Please review and consent to the following data usage policies.</p>
              {[
                { key: "consentClinical", label: "Clinical Care", desc: "Use data for your clinical care and screening decisions" },
                { key: "consentAI", label: "AI-Powered Analysis", desc: "Allow AI models to analyze your data for risk assessment" },
                { key: "consentResearch", label: "Research Use", desc: "Allow de-identified data to be used for research" },
                { key: "consentGenomics", label: "Genomic Data", desc: "Allow storage and analysis of genetic information" },
              ].map((c) => (
                <label key={c.key} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                  <input type="checkbox" className="mt-1"
                    checked={(formData as any)[c.key]}
                    onChange={(e) => updateField(c.key, e.target.checked)} />
                  <div>
                    <span className="font-medium">{c.label}</span>
                    <p className="text-xs text-gray-500">{c.desc}</p>
                  </div>
                </label>
              ))}
            </div>
          )}

          {currentStep === 8 && (
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Review & Submit</h3>
              <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                <p className="text-green-800 font-medium">All information collected. Ready to submit.</p>
                <p className="text-sm text-green-600 mt-1">
                  Upon submission, an initial risk assessment will be generated and
                  a personalized screening recommendation will be computed.
                </p>
              </div>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div className="p-3 bg-gray-50 rounded">
                  <span className="font-medium">Name:</span> {formData.firstName} {formData.lastName}
                </div>
                <div className="p-3 bg-gray-50 rounded">
                  <span className="font-medium">DOB:</span> {formData.dateOfBirth}
                </div>
                <div className="p-3 bg-gray-50 rounded">
                  <span className="font-medium">Density:</span> {formData.breastDensity || "Unknown"}
                </div>
                <div className="p-3 bg-gray-50 rounded">
                  <span className="font-medium">Family Hx:</span> {formData.firstDegreeRelatives} 1st degree
                </div>
              </div>
            </div>
          )}

          {/* Navigation */}
          <div className="flex justify-between mt-8 pt-4 border-t">
            <button
              onClick={prevStep}
              disabled={currentStep === 1}
              className="px-6 py-2 rounded-lg border disabled:opacity-50"
            >
              Back
            </button>
            {currentStep < STEPS.length ? (
              <button onClick={nextStep} className="px-6 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700">
                Continue
              </button>
            ) : (
              <button className="px-6 py-2 rounded-lg bg-green-600 text-white hover:bg-green-700">
                Submit & Generate Assessment
              </button>
            )}
          </div>

          <div className="mt-6">
            <AIInsightsPanel
              feature="Patient Onboarding"
              prompt="Guide new patients through the breast cancer screening onboarding process. Explain: why each demographic and clinical factor matters for risk assessment, the importance of accurate family history reporting, how breast density categories (A-D) affect screening recommendations, what genetic testing involves and when it's indicated, data privacy protections under HIPAA, and what to expect from their personalized screening plan. Provide reassurance and evidence-based context."
              title="AI Onboarding Assistant"
            />
          </div>
        </div>
      </div>
    </div>
  );
}
