// made by murari ambati
export interface DicomStudy {
  studyUid: string;
  patientId: string;
  studyDate: string;
  studyDescription: string;
  modality: string;
  numSeries: number;
  numInstances: number;
  series: DicomSeries[];
}

export interface DicomSeries {
  seriesUid: string;
  seriesDescription: string;
  modality: string;
  laterality: string | null;
  viewPosition: string | null;
  numInstances: number;
  wadoUri: string;
}

export interface AiOverlay {
  seriesUid: string;
  overlayType: "heatmap" | "contour" | "bounding_box";
  findings: AiFinding[];
  gradcamData: number[][] | null;
  biradsPrediction: number;
  biradsConfidence: number;
  densityPrediction: string;
  densityConfidence: number;
}

export interface AiFinding {
  findingId: string;
  category: string;
  confidence: number;
  bbox: { x: number; y: number; width: number; height: number };
  description: string;
}
