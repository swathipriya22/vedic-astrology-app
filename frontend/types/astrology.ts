export type Language =
  | "English"
  | "Telugu"
  | "Hindi"
  | "Tamil"
  | "Kannada"
  | "Malayalam";

export interface LanguageOption {
  value: Language;
  nativeLabel: string;
}

export const LANGUAGE_OPTIONS: LanguageOption[] = [
  { value: "English", nativeLabel: "English" },
  { value: "Telugu", nativeLabel: "తెలుగు" },
  { value: "Hindi", nativeLabel: "हिन्दी" },
  { value: "Tamil", nativeLabel: "தமிழ்" },
  { value: "Kannada", nativeLabel: "ಕನ್ನಡ" },
  { value: "Malayalam", nativeLabel: "മലയാളം" },
];

export interface TimeWindow {
  date_label: string;
  time_range: string;
  guidance: string;
}

export interface GuidanceResponse {
  summary: string;
  best_windows: TimeWindow[];
  avoid_windows: TimeWindow[];
  practical_advice: string;
  astrological_details: string;
  source?: "gemini" | "fallback";
  location_label?: string;
  timezone_label?: string;
}

export interface MuhurthamRequest {
  goal: string;
  city: string;
  days: number;
  language: Language;
}

export interface DailyGuidanceRequest {
  dob: string;
  tob: string;
  birth_city: string;
  question: string;
  language: Language;
}
