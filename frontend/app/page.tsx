"use client";

import { useState } from "react";
import {
  Calendar,
  ChevronDown,
  ChevronUp,
  Clock,
  Compass,
  Globe,
  Info,
  Lightbulb,
  Loader2,
  MapPin,
  PauseCircle,
  Sparkles,
} from "lucide-react";
import { fetchDailyGuidance, fetchMuhurtham } from "@/lib/api";
import {
  LANGUAGE_OPTIONS,
  type GuidanceResponse,
  type Language,
} from "@/types/astrology";

const PRESET_GOALS = [
  "Buying a vehicle",
  "Housewarming",
  "Signing a contract",
  "Starting a new project",
  "Job interview / career move",
];

const QUICK_CITIES = [
  "Hyderabad",
  "Bengaluru",
  "Chennai",
  "Mumbai",
  "Dallas",
  "London",
];

export default function HomePage() {
  const [language, setLanguage] = useState<Language>("English");
  const [mode, setMode] = useState<"muhurtham" | "daily">("muhurtham");

  // Mode B (Muhurtham) inputs
  const [goal, setGoal] = useState(PRESET_GOALS[0]);
  const [customGoal, setCustomGoal] = useState("");
  const [city, setCity] = useState("Hyderabad");
  const [days, setDays] = useState<number>(14);

  // Mode A (Daily / Birth Guidance) inputs
  const [dob, setDob] = useState("1994-06-15");
  const [tob, setTob] = useState("08:30");
  const [birthCity, setBirthCity] = useState("Bengaluru");
  const [question, setQuestion] = useState("");

  // Result & UI state
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<GuidanceResponse | null>(null);
  const [showWhy, setShowWhy] = useState(false);
  const [lastSubmittedMode, setLastSubmittedMode] = useState<
    "muhurtham" | "daily" | null
  >(null);

  const effectiveGoal = customGoal.trim() || goal;

  const runQuery = async (
    targetMode: "muhurtham" | "daily",
    targetLang: Language
  ) => {
    setLoading(true);
    setError(null);
    setShowWhy(false);

    try {
      let data: GuidanceResponse;
      if (targetMode === "muhurtham") {
        if (!city.trim()) {
          throw new Error("Please enter a city to calculate local timings.");
        }
        data = await fetchMuhurtham({
          goal: effectiveGoal,
          city: city.trim(),
          days,
          language: targetLang,
        });
      } else {
        if (!dob || !tob || !birthCity.trim()) {
          throw new Error(
            "Please enter your date of birth, time of birth, and birth city."
          );
        }
        data = await fetchDailyGuidance({
          dob,
          tob,
          birth_city: birthCity.trim(),
          question: question.trim(),
          language: targetLang,
        });
      }
      setResult(data);
      setLastSubmittedMode(targetMode);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong while checking timings."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await runQuery(mode, language);
  };

  const handleLanguageChange = async (newLang: Language) => {
    setLanguage(newLang);
    if (result && lastSubmittedMode && !loading) {
      await runQuery(lastSubmittedMode, newLang);
    }
  };

  return (
    <div className="min-h-screen bg-stone-50 text-stone-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-20 border-b border-stone-200/90 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-stone-900 sm:text-lg">
                Plain-Language Vedic Guide
              </h1>
              <p className="text-xs text-stone-500">
                Clear timings &amp; everyday guidance without jargon
              </p>
            </div>
          </div>

          {/* 6-Language Switcher */}
          <div className="flex items-center gap-2">
            <Globe className="h-4 w-4 text-stone-400" aria-hidden="true" />
            <div className="hidden items-center gap-1 rounded-full border border-stone-200 bg-stone-100/80 p-1 md:flex">
              {LANGUAGE_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => handleLanguageChange(opt.value)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    language === opt.value
                      ? "bg-amber-700 text-white shadow-xs"
                      : "text-stone-600 hover:bg-white hover:text-stone-900"
                  }`}
                >
                  {opt.nativeLabel}
                </button>
              ))}
            </div>

            <select
              aria-label="Select Language"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value as Language)}
              className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm font-medium text-stone-700 focus:border-amber-600 focus:outline-none md:hidden"
            >
              {LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.nativeLabel} ({opt.value})
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      {/* Main Responsive Two-Column Workspace */}
      <main className="mx-auto grid max-w-6xl grid-cols-1 gap-8 px-5 py-8 sm:px-6 lg:grid-cols-12">
        {/* Left Column (~40%): Inputs & Controls */}
        <section className="lg:col-span-5">
          <div className="rounded-2xl border border-stone-200/90 bg-white p-6 shadow-xs space-y-6">
            {/* Mode Switcher Tabs */}
            <div className="grid grid-cols-2 rounded-xl bg-stone-100 p-1 text-sm font-medium">
              <button
                type="button"
                onClick={() => {
                  setMode("muhurtham");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-1.5 rounded-lg py-2.5 transition ${
                  mode === "muhurtham"
                    ? "bg-white text-stone-900 shadow-xs"
                    : "text-stone-600 hover:text-stone-900"
                }`}
              >
                <Calendar className="h-4 w-4 text-amber-700" />
                Find a Good Time
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode("daily");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-1.5 rounded-lg py-2.5 transition ${
                  mode === "daily"
                    ? "bg-white text-stone-900 shadow-xs"
                    : "text-stone-600 hover:text-stone-900"
                }`}
              >
                <Compass className="h-4 w-4 text-amber-700" />
                Daily / Birth Guide
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              {mode === "muhurtham" ? (
                <>
                  {/* Goal Chips */}
                  <div>
                    <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-stone-500">
                      What are you planning?
                    </label>
                    <div className="flex flex-wrap gap-2">
                      {PRESET_GOALS.map((preset) => {
                        const selected =
                          !customGoal.trim() && goal === preset;
                        return (
                          <button
                            key={preset}
                            type="button"
                            onClick={() => {
                              setGoal(preset);
                              setCustomGoal("");
                            }}
                            className={`rounded-lg border px-3 py-1.5 text-sm transition ${
                              selected
                                ? "border-amber-600 bg-amber-50 font-medium text-amber-900"
                                : "border-stone-200 bg-white text-stone-700 hover:bg-stone-50"
                            }`}
                          >
                            {preset}
                          </button>
                        );
                      })}
                    </div>
                    <input
                      type="text"
                      value={customGoal}
                      onChange={(e) => setCustomGoal(e.target.value)}
                      placeholder="Or type another goal (e.g., launching a shop)"
                      className="mt-2.5 w-full rounded-xl border border-stone-200 bg-stone-50/70 px-3 py-2 text-sm text-stone-800 placeholder:text-stone-400 focus:border-amber-600 focus:bg-white focus:outline-none"
                    />
                  </div>

                  {/* City & Look Ahead */}
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="muhurtham-city"
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                      >
                        City
                      </label>
                      <div className="relative">
                        <MapPin className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                        <input
                          id="muhurtham-city"
                          type="text"
                          value={city}
                          onChange={(e) => setCity(e.target.value)}
                          placeholder="e.g., Hyderabad, Dallas"
                          className="w-full rounded-xl border border-stone-300 py-2 pl-9 pr-3 text-sm focus:border-amber-600 focus:outline-none"
                        />
                      </div>
                    </div>

                    <div>
                      <label
                        htmlFor="muhurtham-days"
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                      >
                        Look Ahead
                      </label>
                      <select
                        id="muhurtham-days"
                        value={days}
                        onChange={(e) => setDays(Number(e.target.value))}
                        className="w-full rounded-xl border border-stone-300 bg-white px-3 py-2 text-sm focus:border-amber-600 focus:outline-none"
                      >
                        <option value={7}>Next 7 days</option>
                        <option value={14}>Next 14 days</option>
                      </select>
                    </div>
                  </div>

                  {/* Quick City Chips */}
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-xs text-stone-400">Quick fill:</span>
                    {QUICK_CITIES.map((c) => (
                      <button
                        key={c}
                        type="button"
                        onClick={() => setCity(c)}
                        className="rounded-md bg-stone-100 px-2 py-0.5 text-xs text-stone-600 hover:bg-stone-200"
                      >
                        {c}
                      </button>
                    ))}
                  </div>
                </>
              ) : (
                <>
                  {/* Birth Details */}
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label
                        htmlFor="dob"
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                      >
                        Date of Birth
                      </label>
                      <input
                        id="dob"
                        type="date"
                        value={dob}
                        onChange={(e) => setDob(e.target.value)}
                        required
                        className="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm focus:border-amber-600 focus:outline-none"
                      />
                    </div>
                    <div>
                      <label
                        htmlFor="tob"
                        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                      >
                        Time of Birth
                      </label>
                      <input
                        id="tob"
                        type="time"
                        value={tob}
                        onChange={(e) => setTob(e.target.value)}
                        required
                        className="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm focus:border-amber-600 focus:outline-none"
                      />
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="birth-city"
                      className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                    >
                      Birth City
                    </label>
                    <div className="relative">
                      <MapPin className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-stone-400" />
                      <input
                        id="birth-city"
                        type="text"
                        value={birthCity}
                        onChange={(e) => setBirthCity(e.target.value)}
                        placeholder="e.g., Bengaluru, India"
                        required
                        className="w-full rounded-xl border border-stone-300 py-2 pl-9 pr-3 text-sm focus:border-amber-600 focus:outline-none"
                      />
                    </div>
                  </div>

                  <div>
                    <label
                      htmlFor="question"
                      className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-stone-500"
                    >
                      Optional Question
                    </label>
                    <textarea
                      id="question"
                      rows={3}
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder="e.g., How does this week look for an important career conversation?"
                      className="w-full rounded-xl border border-stone-300 px-3 py-2 text-sm focus:border-amber-600 focus:outline-none"
                    />
                  </div>
                </>
              )}

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-stone-900 py-3 text-sm font-semibold text-white transition hover:bg-stone-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Calculating local timings...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4 text-amber-300" />
                    Get Plain-Language Guidance
                  </>
                )}
              </button>
            </form>
          </div>
        </section>

        {/* Right Column (~60%): Action-First Results */}
        <section className="lg:col-span-7">
          {error && (
            <div className="mb-5 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
              <p className="font-semibold">Unable to fetch timings</p>
              <p className="mt-1 text-amber-900/90">{error}</p>
            </div>
          )}

          {!result && !loading && (
            <div className="flex h-full min-h-[380px] flex-col items-center justify-center rounded-2xl border border-dashed border-stone-300 bg-white/70 p-8 text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-50 text-amber-700">
                <Sparkles className="h-6 w-6" />
              </div>
              <h2 className="text-base font-semibold text-stone-800">
                Ready when you are
              </h2>
              <p className="mt-2 max-w-md text-sm leading-relaxed text-stone-500">
                Pick a goal or enter your birth details on the left to see
                verified local time windows in{" "}
                <span className="font-medium text-stone-700">{language}</span>,
                written in calm everyday language with optional astrological
                details tucked below.
              </p>
            </div>
          )}

          {loading && !result && (
            <div className="flex h-full min-h-[380px] flex-col items-center justify-center rounded-2xl border border-stone-200 bg-white p-8 text-center">
              <Loader2 className="mb-3 h-7 w-7 animate-spin text-amber-700" />
              <p className="text-sm font-medium text-stone-700">
                Computing local sunrise, planetary positions, and clean windows...
              </p>
            </div>
          )}

          {result && (
            <div className="space-y-5">
              {/* Location & Timezone Header */}
              {(result.location_label || result.timezone_label) && (
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-stone-500">
                  <span className="inline-flex items-center gap-1.5 font-medium text-stone-600">
                    <MapPin className="h-3.5 w-3.5 text-amber-700" />
                    {result.location_label}
                    {result.timezone_label ? ` · ${result.timezone_label}` : ""}
                  </span>
                  <span className="rounded-full bg-stone-200/70 px-2.5 py-0.5 text-[11px] font-medium text-stone-600">
                    {language}
                  </span>
                </div>
              )}

              {/* 2-Sentence Plain-Language Summary */}
              <div className="rounded-2xl border border-amber-200/80 bg-amber-50/75 p-5">
                <div className="mb-1.5 flex items-center gap-2 text-sm font-semibold text-amber-950">
                  <Sparkles className="h-4 w-4 text-amber-700" />
                  Plain-Language Summary
                </div>
                <p className="text-sm leading-relaxed text-stone-800">
                  {result.summary}
                </p>
              </div>

              {/* Best Time Windows (Emerald Accents) */}
              <div className="space-y-2.5">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-emerald-800">
                  Best Time Windows
                </h3>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {result.best_windows.map((w, idx) => (
                    <div
                      key={`${w.date_label}-${idx}`}
                      className="rounded-xl border border-emerald-200 bg-white p-4 shadow-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1 text-sm font-semibold text-emerald-950">
                        <span>{w.date_label}</span>
                        <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-800">
                          <Clock className="h-3.5 w-3.5" />
                          {w.time_range}
                        </span>
                      </div>
                      <p className="mt-2 text-sm leading-relaxed text-stone-600">
                        {w.guidance}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Windows to Pause / Avoid (Neutral Amber/Slate — No Harsh Red) */}
              {result.avoid_windows.length > 0 && (
                <div className="space-y-2.5">
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-stone-500">
                    Windows to Pause / Keep Light
                  </h3>
                  <div className="space-y-2.5">
                    {result.avoid_windows.map((w, idx) => (
                      <div
                        key={`${w.date_label}-avoid-${idx}`}
                        className="rounded-xl border border-stone-200 bg-stone-100/80 p-4"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-1 text-sm font-medium text-stone-800">
                          <span>{w.date_label}</span>
                          <span className="inline-flex items-center gap-1 rounded-md bg-amber-100/70 px-2 py-0.5 text-xs font-medium text-amber-900">
                            <PauseCircle className="h-3.5 w-3.5" />
                            {w.time_range}
                          </span>
                        </div>
                        <p className="mt-1.5 text-sm leading-relaxed text-stone-600">
                          {w.guidance}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Practical Tip */}
              <div className="rounded-xl border border-stone-200 bg-white p-4">
                <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-stone-500">
                  <Lightbulb className="h-3.5 w-3.5 text-amber-600" />
                  Practical Tip
                </div>
                <p className="mt-1.5 text-sm leading-relaxed text-stone-700">
                  {result.practical_advice}
                </p>
              </div>

              {/* Expandable "Show Astrological Reason" Accordion Drawer */}
              <div className="overflow-hidden rounded-xl border border-stone-200 bg-white">
                <button
                  type="button"
                  onClick={() => setShowWhy((prev) => !prev)}
                  aria-expanded={showWhy}
                  className="flex w-full items-center justify-between px-4 py-3.5 text-sm font-medium text-stone-700 transition hover:bg-stone-50"
                >
                  <span>Show Astrological Reason</span>
                  {showWhy ? (
                    <ChevronUp className="h-4 w-4 text-stone-500" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-stone-500" />
                  )}
                </button>
                {showWhy && (
                  <div className="border-t border-stone-100 bg-stone-50/70 px-4 py-3.5 text-xs leading-relaxed text-stone-600">
                    {result.astrological_details}
                  </div>
                )}
              </div>

              {/* Subtle Mode Source Indicator */}
              {result.source === "fallback" && (
                <div className="flex items-start gap-2 rounded-xl border border-stone-200/80 bg-stone-100/60 px-3.5 py-2.5 text-xs text-stone-500">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-stone-400" />
                  <span>
                    Showing verified Swiss Ephemeris timings with local
                    multilingual templates. Add your{" "}
                    <code className="rounded bg-stone-200/70 px-1 py-0.5 text-[11px] text-stone-700">
                      GEMINI_API_KEY
                    </code>{" "}
                    to <code className="rounded bg-stone-200/70 px-1 py-0.5 text-[11px] text-stone-700">backend/.env</code>{" "}
                    to enable live Gemini explanations.
                  </span>
                </div>
              )}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
