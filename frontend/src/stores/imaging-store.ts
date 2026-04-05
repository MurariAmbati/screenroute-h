// made by murari ambati
import { create } from "zustand";
import type { DicomStudy, DicomSeries } from "@/types/imaging";

interface ImagingState {
  studies: DicomStudy[];
  selectedStudy: DicomStudy | null;
  selectedSeries: DicomSeries | null;
  aiOverlayVisible: boolean;
  windowCenter: number;
  windowWidth: number;
  setStudies: (studies: DicomStudy[]) => void;
  selectStudy: (study: DicomStudy) => void;
  selectSeries: (series: DicomSeries) => void;
  toggleAiOverlay: () => void;
  setWindowLevel: (center: number, width: number) => void;
}

export const useImagingStore = create<ImagingState>((set) => ({
  studies: [],
  selectedStudy: null,
  selectedSeries: null,
  aiOverlayVisible: false,
  windowCenter: 2048,
  windowWidth: 4096,
  setStudies: (studies) => set({ studies }),
  selectStudy: (study) => set({ selectedStudy: study }),
  selectSeries: (series) => set({ selectedSeries: series }),
  toggleAiOverlay: () => set((s) => ({ aiOverlayVisible: !s.aiOverlayVisible })),
  setWindowLevel: (center, width) => set({ windowCenter: center, windowWidth: width }),
}));
