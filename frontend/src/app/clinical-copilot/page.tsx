// made by murari ambati
"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function ClinicalCopilotRedirect() {
  const router = useRouter();
  useEffect(() => { router.replace("/command-center"); }, [router]);
  return null;
}
