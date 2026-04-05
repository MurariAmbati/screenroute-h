// made by murari ambati
"use client";

import { useEffect, useState } from "react";
import { useScreeningProfileStore, type FamilyMember, type ProfileData } from "@/stores/screening-profile-store";
import {
  User, Heart, Dna, Stethoscope, Apple, Users,
  ChevronRight, ChevronLeft, CheckCircle2, Lock,
  AlertCircle, Zap,
} from "lucide-react";

const STEPS = [
  { id: 0, label: "Demographics", icon: <User className="h-4 w-4" /> },
  { id: 1, label: "Reproductive", icon: <Heart className="h-4 w-4" /> },
  { id: 2, label: "Breast Health", icon: <Stethoscope className="h-4 w-4" /> },
  { id: 3, label: "Genetics", icon: <Dna className="h-4 w-4" /> },
  { id: 4, label: "Family History", icon: <Users className="h-4 w-4" /> },
  { id: 5, label: "Lifestyle", icon: <Apple className="h-4 w-4" /> },
];

function FieldRow({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
  return (
    <div className="mb-4">
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      {children}
      {hint && <p className="text-xs text-gray-400 mt-1">{hint}</p>}
    </div>
  );
}

function InputNum({ value, onChange, min, max, step }: { value: number; onChange: (v: number) => void; min?: number; max?: number; step?: number }) {
  return (
    <input
      type="number"
      value={value}
      onChange={(e) => onChange(Number(e.target.value))}
      min={min}
      max={max}
      step={step}
      className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary"
    />
  );
}

function Select({ value, onChange, options }: { value: string; onChange: (v: string) => void; options: { value: string; label: string }[] }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full px-3 py-2 rounded-lg border border-gray-200 bg-gray-50 text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary"
    >
      {options.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </select>
  );
}

function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <label className="flex items-center gap-3 cursor-pointer">
      <div
        onClick={() => onChange(!checked)}
        className={`relative w-10 h-5 rounded-full transition-colors ${checked ? "bg-primary" : "bg-gray-200"}`}
      >
        <div className={`absolute top-0.5 left-0.5 h-4 w-4 rounded-full bg-white transition-transform shadow ${checked ? "translate-x-5" : ""}`} />
      </div>
      <span className="text-sm">{label}</span>
    </label>
  );
}

const RELATIONS = ["mother", "sister", "daughter", "maternal grandmother", "paternal grandmother", "maternal aunt", "paternal aunt"];

export default function ProfileBuilderPage() {
  const store = useScreeningProfileStore();
  const [step, setStep] = useState(0);
  const [mounted, setMounted] = useState(false);
  const [familyInput, setFamilyInput] = useState<Partial<FamilyMember>>({ relation: "mother", cancer: false });

  useEffect(() => {
    store.hydrate();
    setMounted(true);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!mounted) {
    return <div className="min-h-screen flex items-center justify-center"><div className="h-5 w-5 border-2 border-primary/30 border-t-primary rounded-full animate-spin" /></div>;
  }

  const p = store.profile;
  const set = <K extends keyof ProfileData>(key: K, value: ProfileData[K]) => store.setProfileField(key, value);

  const completeStep = () => {
    store.markStepComplete(step);
    if (step < 5) setStep(step + 1);
  };

  const addFamilyMember = () => {
    if (!familyInput.relation) return;
    const member: FamilyMember = {
      relation: familyInput.relation,
      cancer: familyInput.cancer || false,
      cancerType: familyInput.cancerType,
      ageAtDiagnosis: familyInput.ageAtDiagnosis,
      bilateral: familyInput.bilateral,
    };
    store.setProfileField("familyMembers", [...p.familyMembers, member]);
    setFamilyInput({ relation: "sister", cancer: false });
  };

  const removeFamilyMember = (idx: number) => {
    store.setProfileField("familyMembers", p.familyMembers.filter((_, i) => i !== idx));
  };

  const completeness = store.getProfileCompleteness();
  const riskScore = store.getCompositeRiskScore();

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold">Patient Profile Builder</h1>
            <p className="text-gray-500 text-sm mt-1">Complete all 6 sections to unlock your full risk profile and personalized screening plan</p>
          </div>
          <div className="text-right">
            <div className="text-sm font-bold text-primary">{completeness}% Complete</div>
            <div className="w-32 h-2 bg-gray-100 rounded-full mt-1">
              <div className="h-full bg-primary rounded-full transition-all duration-500" style={{ width: `${completeness}%` }} />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-4 gap-6">
          {/* Step sidebar */}
          <div className="col-span-1">
            <div className="bg-white rounded-xl border border-gray-200 p-4 sticky top-20">
              <div className="space-y-1">
                {STEPS.map((s) => {
                  const done = store.completedSteps.includes(s.id);
                  const current = step === s.id;
                  return (
                    <button
                      key={s.id}
                      onClick={() => setStep(s.id)}
                      className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors text-left ${
                        current
                          ? "bg-primary/10 text-primary font-medium"
                          : done
                          ? "text-emerald-600 hover:bg-emerald-50"
                          : "text-gray-600 hover:bg-gray-50"
                      }`}
                    >
                      {done ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-500 flex-shrink-0" />
                      ) : (
                        <span className="flex-shrink-0">{s.icon}</span>
                      )}
                      <span className="truncate">{s.label}</span>
                    </button>
                  );
                })}
              </div>

              {/* Quick risk preview */}
              <div className="mt-6 pt-4 border-t border-gray-100">
                <div className="text-xs font-semibold text-gray-500 uppercase mb-2">Risk Preview</div>
                <div className={`text-2xl font-bold ${riskScore >= 50 ? "text-red-600" : riskScore >= 25 ? "text-amber-600" : "text-emerald-600"}`}>
                  {riskScore}
                </div>
                <div className="text-xs text-gray-500">Composite risk score</div>
                <div className="w-full h-2 bg-gray-100 rounded-full mt-2">
                  <div
                    className={`h-full rounded-full transition-all ${riskScore >= 50 ? "bg-red-500" : riskScore >= 25 ? "bg-amber-500" : "bg-emerald-500"}`}
                    style={{ width: `${riskScore}%` }}
                  />
                </div>
              </div>

              {/* XP earned */}
              <div className="mt-4 pt-4 border-t border-gray-100">
                <div className="flex items-center gap-1 text-xs text-amber-600 font-medium">
                  <Zap className="h-3 w-3" /> {store.xp} XP earned
                </div>
              </div>
            </div>
          </div>

          {/* Form area */}
          <div className="col-span-3">
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <div className="flex items-center gap-2 mb-6">
                {STEPS[step].icon}
                <h2 className="text-lg font-bold">{STEPS[step].label}</h2>
                {store.completedSteps.includes(step) && (
                  <span className="text-xs bg-emerald-100 text-emerald-700 px-2 py-0.5 rounded-full font-medium">Completed</span>
                )}
              </div>

              {/* Step 0: Demographics */}
              {step === 0 && (
                <div className="grid grid-cols-2 gap-x-6">
                  <FieldRow label="Age" hint="Current age in years">
                    <InputNum value={p.age} onChange={(v) => set("age", v)} min={18} max={100} />
                  </FieldRow>
                  <FieldRow label="BMI" hint="Body Mass Index (kg/m²)">
                    <InputNum value={p.bmi} onChange={(v) => set("bmi", v)} min={15} max={60} step={0.1} />
                  </FieldRow>
                  <FieldRow label="Race">
                    <Select value={p.race} onChange={(v) => set("race", v)} options={[
                      { value: "white", label: "White" },
                      { value: "black", label: "Black / African American" },
                      { value: "asian", label: "Asian" },
                      { value: "hispanic", label: "Hispanic / Latina" },
                      { value: "native", label: "American Indian / Alaska Native" },
                      { value: "pacific", label: "Native Hawaiian / Pacific Islander" },
                      { value: "other", label: "Other / Multiracial" },
                    ]} />
                  </FieldRow>
                  <FieldRow label="Ethnicity">
                    <Select value={p.ethnicity} onChange={(v) => set("ethnicity", v)} options={[
                      { value: "non-hispanic", label: "Non-Hispanic" },
                      { value: "hispanic", label: "Hispanic / Latino" },
                    ]} />
                  </FieldRow>
                </div>
              )}

              {/* Step 1: Reproductive */}
              {step === 1 && (
                <div className="grid grid-cols-2 gap-x-6">
                  <FieldRow label="Age at Menarche" hint="Age at first period">
                    <InputNum value={p.ageAtMenarche} onChange={(v) => set("ageAtMenarche", v)} min={8} max={20} />
                  </FieldRow>
                  <FieldRow label="Age at First Live Birth" hint="Leave 0 if nulliparous">
                    <InputNum value={p.ageAtFirstBirth ?? 0} onChange={(v) => set("ageAtFirstBirth", v || null)} min={0} max={50} />
                  </FieldRow>
                  <FieldRow label="Number of Live Births">
                    <InputNum value={p.numBirths} onChange={(v) => set("numBirths", v)} min={0} max={15} />
                  </FieldRow>
                  <FieldRow label="Menopausal Status">
                    <Select value={p.menopausalStatus} onChange={(v) => set("menopausalStatus", v as ProfileData["menopausalStatus"])} options={[
                      { value: "pre", label: "Pre-menopausal" },
                      { value: "peri", label: "Peri-menopausal" },
                      { value: "post", label: "Post-menopausal" },
                    ]} />
                  </FieldRow>
                  <div className="col-span-2">
                    <Toggle checked={p.hrtUse} onChange={(v) => set("hrtUse", v)} label="Hormone Replacement Therapy (HRT)" />
                    {p.hrtUse && (
                      <div className="mt-3 ml-12">
                        <FieldRow label="Years of HRT Use">
                          <InputNum value={p.hrtYears} onChange={(v) => set("hrtYears", v)} min={0} max={30} />
                        </FieldRow>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Step 2: Breast Health */}
              {step === 2 && (
                <div className="grid grid-cols-2 gap-x-6">
                  <FieldRow label="Breast Density" hint="BI-RADS density category from most recent mammogram">
                    <Select value={p.breastDensity} onChange={(v) => set("breastDensity", v as ProfileData["breastDensity"])} options={[
                      { value: "a", label: "A — Almost entirely fatty" },
                      { value: "b", label: "B — Scattered fibroglandular" },
                      { value: "c", label: "C — Heterogeneously dense" },
                      { value: "d", label: "D — Extremely dense" },
                    ]} />
                  </FieldRow>
                  <FieldRow label="Number of Prior Breast Biopsies">
                    <InputNum value={p.priorBiopsies} onChange={(v) => set("priorBiopsies", v)} min={0} max={20} />
                  </FieldRow>
                  <div className="space-y-3 col-span-2">
                    <Toggle checked={p.atypicalHyperplasia} onChange={(v) => set("atypicalHyperplasia", v)} label="Atypical Ductal or Lobular Hyperplasia (ADH/ALH)" />
                    <Toggle checked={p.lcis} onChange={(v) => set("lcis", v)} label="Lobular Carcinoma In Situ (LCIS)" />
                  </div>
                </div>
              )}

              {/* Step 3: Genetics */}
              {step === 3 && (
                <div>
                  <Toggle checked={p.geneticTestingDone} onChange={(v) => set("geneticTestingDone", v)} label="Genetic testing has been performed" />
                  {p.geneticTestingDone ? (
                    <div className="mt-6 space-y-3 ml-2">
                      <p className="text-xs text-gray-500 mb-2">Select any pathogenic/likely-pathogenic variants identified:</p>
                      <Toggle checked={p.brca1} onChange={(v) => set("brca1", v)} label="BRCA1 Pathogenic Variant" />
                      <Toggle checked={p.brca2} onChange={(v) => set("brca2", v)} label="BRCA2 Pathogenic Variant" />
                      <Toggle checked={p.palb2} onChange={(v) => set("palb2", v)} label="PALB2 Pathogenic Variant" />
                      <Toggle checked={p.chek2} onChange={(v) => set("chek2", v)} label="CHEK2 Pathogenic Variant" />
                      <Toggle checked={p.atm} onChange={(v) => set("atm", v)} label="ATM Pathogenic Variant" />
                    </div>
                  ) : (
                    <div className="mt-4 p-4 bg-blue-50 rounded-lg border border-blue-200">
                      <div className="flex items-start gap-2">
                        <AlertCircle className="h-4 w-4 text-blue-600 mt-0.5 flex-shrink-0" />
                        <div>
                          <p className="text-sm text-blue-800 font-medium">Genetic testing not yet performed</p>
                          <p className="text-xs text-blue-600 mt-1">
                            NCCN recommends genetic counseling and testing for women with ≥20% lifetime risk,
                            strong family history, or Ashkenazi Jewish heritage. Talk to your provider about
                            multi-gene panel testing.
                          </p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Step 4: Family History */}
              {step === 4 && (
                <div>
                  {/* Existing members */}
                  {p.familyMembers.length > 0 && (
                    <div className="mb-6">
                      <h3 className="text-sm font-semibold mb-2">Recorded Family Members</h3>
                      <div className="space-y-2">
                        {p.familyMembers.map((fm, idx) => (
                          <div key={idx} className={`flex items-center justify-between p-3 rounded-lg border ${fm.cancer ? "bg-red-50 border-red-200" : "bg-gray-50 border-gray-200"}`}>
                            <div>
                              <span className="text-sm font-medium capitalize">{fm.relation}</span>
                              {fm.cancer ? (
                                <span className="text-xs text-red-600 ml-2">
                                  {fm.cancerType || "breast cancer"} at age {fm.ageAtDiagnosis || "unknown"}
                                  {fm.bilateral ? " (bilateral)" : ""}
                                </span>
                              ) : (
                                <span className="text-xs text-gray-500 ml-2">No cancer</span>
                              )}
                            </div>
                            <button onClick={() => removeFamilyMember(idx)} className="text-xs text-red-500 hover:text-red-700">Remove</button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Add new member */}
                  <div className="bg-gray-50 rounded-xl border border-gray-200 p-4">
                    <h3 className="text-sm font-semibold mb-3">Add Family Member</h3>
                    <div className="grid grid-cols-2 gap-4">
                      <FieldRow label="Relation">
                        <Select value={familyInput.relation || "mother"} onChange={(v) => setFamilyInput({ ...familyInput, relation: v })} options={RELATIONS.map((r) => ({ value: r, label: r.charAt(0).toUpperCase() + r.slice(1) }))} />
                      </FieldRow>
                      <div>
                        <Toggle
                          checked={familyInput.cancer || false}
                          onChange={(v) => setFamilyInput({ ...familyInput, cancer: v })}
                          label="Diagnosed with cancer"
                        />
                      </div>
                    </div>
                    {familyInput.cancer && (
                      <div className="grid grid-cols-3 gap-4 mt-3">
                        <FieldRow label="Cancer Type">
                          <Select value={familyInput.cancerType || "breast"} onChange={(v) => setFamilyInput({ ...familyInput, cancerType: v })} options={[
                            { value: "breast", label: "Breast Cancer" },
                            { value: "ovarian", label: "Ovarian Cancer" },
                            { value: "pancreatic", label: "Pancreatic Cancer" },
                            { value: "prostate", label: "Prostate Cancer" },
                            { value: "other", label: "Other" },
                          ]} />
                        </FieldRow>
                        <FieldRow label="Age at Diagnosis">
                          <InputNum value={familyInput.ageAtDiagnosis || 50} onChange={(v) => setFamilyInput({ ...familyInput, ageAtDiagnosis: v })} min={20} max={100} />
                        </FieldRow>
                        <div className="pt-6">
                          <Toggle checked={familyInput.bilateral || false} onChange={(v) => setFamilyInput({ ...familyInput, bilateral: v })} label="Bilateral" />
                        </div>
                      </div>
                    )}
                    <button
                      onClick={addFamilyMember}
                      className="mt-3 px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                      Add Family Member
                    </button>
                  </div>
                </div>
              )}

              {/* Step 5: Lifestyle */}
              {step === 5 && (
                <div className="grid grid-cols-2 gap-x-6">
                  <FieldRow label="Alcohol Consumption (drinks/week)" hint="1 drink = 12oz beer, 5oz wine, 1.5oz spirits">
                    <InputNum value={p.alcoholDrinksPerWeek} onChange={(v) => set("alcoholDrinksPerWeek", v)} min={0} max={50} />
                  </FieldRow>
                  <FieldRow label="Exercise (hours/week)" hint="Moderate-to-vigorous physical activity">
                    <InputNum value={p.exerciseHoursPerWeek} onChange={(v) => set("exerciseHoursPerWeek", v)} min={0} max={40} step={0.5} />
                  </FieldRow>
                  <FieldRow label="Smoking Status">
                    <Select value={p.smokingStatus} onChange={(v) => set("smokingStatus", v as ProfileData["smokingStatus"])} options={[
                      { value: "never", label: "Never" },
                      { value: "former", label: "Former" },
                      { value: "current", label: "Current" },
                    ]} />
                  </FieldRow>
                </div>
              )}

              {/* Nav buttons */}
              <div className="flex items-center justify-between mt-8 pt-4 border-t border-gray-100">
                <button
                  onClick={() => setStep(Math.max(0, step - 1))}
                  disabled={step === 0}
                  className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 disabled:opacity-30"
                >
                  <ChevronLeft className="h-4 w-4" /> Previous
                </button>
                <button
                  onClick={completeStep}
                  className="flex items-center gap-2 px-6 py-2.5 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors"
                >
                  {store.completedSteps.includes(step) ? (
                    <>
                      {step < 5 ? "Next Section" : "Review Complete"}
                      <ChevronRight className="h-4 w-4" />
                    </>
                  ) : (
                    <>
                      Save & Continue
                      <span className="text-xs bg-white/20 px-1.5 py-0.5 rounded">+50 XP</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Summary card at bottom after complete */}
            {store.profileComplete && (
              <div className="mt-6 bg-emerald-50 rounded-xl border border-emerald-200 p-6">
                <div className="flex items-center gap-2 mb-3">
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                  <h3 className="text-lg font-bold text-emerald-800">Profile Complete</h3>
                </div>
                <p className="text-sm text-emerald-700 mb-4">
                  Your risk profile is ready. Visit the <a href="/risk-trajectory" className="underline font-medium">Risk Trajectory Engine</a> to see your personalized risk curves,
                  or check the <a href="/command-center" className="underline font-medium">Command Center</a> for your next steps.
                </p>
                <div className="grid grid-cols-3 gap-4 text-center">
                  <div>
                    <div className="text-2xl font-bold text-emerald-700">{riskScore}</div>
                    <div className="text-xs text-emerald-600">Risk Score</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-emerald-700">{p.familyMembers.filter((f) => f.cancer).length}</div>
                    <div className="text-xs text-emerald-600">Family Cancers</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-emerald-700">{[p.brca1, p.brca2, p.palb2, p.chek2, p.atm].filter(Boolean).length}</div>
                    <div className="text-xs text-emerald-600">Gene Variants</div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
