import { useState } from "react";
import { Palette, Loader2, AlertCircle } from "lucide-react";
import api from "@/lib/api";
import { useVoiceStore } from "@/store/voiceStore";

import AudioPlayer from "@/components/AudioPlayer";
import LanguageSelect from "@/components/LanguageSelect";
import GenerationSettings, { GenSettings } from "@/components/GenerationSettings";

const GENDER_OPTIONS = [
  { label: "Male", value: "male" },
  { label: "Female", value: "female" },
];

const AGE_OPTIONS = [
  { label: "Child", value: "child" },
  { label: "Teenager", value: "teenager" },
  { label: "Young Adult", value: "young adult" },
  { label: "Middle-aged", value: "middle-aged" },
  { label: "Elderly", value: "elderly" },
];

const PITCH_OPTIONS = [
  { label: "Very Low", value: "very low pitch" },
  { label: "Low", value: "low pitch" },
  { label: "Moderate", value: "moderate pitch" },
  { label: "High", value: "high pitch" },
  { label: "Very High", value: "very high pitch" },
];

const ACCENT_OPTIONS = [
  { label: "American", value: "american accent" },
  { label: "British", value: "british accent" },
  { label: "Australian", value: "australian accent" },
  { label: "Chinese", value: "chinese accent" },
  { label: "Indian", value: "indian accent" },
  { label: "Canadian", value: "canadian accent" },
  { label: "Korean", value: "korean accent" },
  { label: "Japanese", value: "japanese accent" },
  { label: "Russian", value: "russian accent" },
  { label: "Portuguese", value: "portuguese accent" },
];

const DIALECT_OPTIONS = [
  { label: "Henan / 河南话", value: "河南话" },
  { label: "Sichuan / 四川话", value: "四川话" },
  { label: "Northeast / 东北话", value: "东北话" },
  { label: "Shaanxi / 陕西话", value: "陕西话" },
  { label: "Guizhou / 贵州话", value: "贵州话" },
  { label: "Yunnan / 云南话", value: "云南话" },
  { label: "Guilin / 桂林话", value: "桂林话" },
  { label: "Jinan / 济南话", value: "济南话" },
  { label: "Gansu / 甘肃话", value: "甘肃话" },
  { label: "Qingdao / 青岛话", value: "青岛话" },
];

export default function VoiceDesignPage() {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState("");
  const [gender, setGender] = useState("");
  const [age, setAge] = useState("");
  const [pitch, setPitch] = useState("");
  const [accent, setAccent] = useState("");
  const [dialect, setDialect] = useState("");
  const [whisper, setWhisper] = useState(false);
  const [settings, setSettings] = useState<GenSettings>({
    num_step: 32,
    guidance_scale: 2.0,
    speed: 1.0,
    duration: null,
    denoise: true,
    postprocess_output: true,
  });

  const { generating, generatedAudioUrl, generationError, setGenerating, setGeneratedAudio, setGenerationError, clearGeneration } =
    useVoiceStore();

  const buildInstruct = (): string => {
    const parts: string[] = [];
    if (gender) parts.push(gender);
    if (age) parts.push(age);
    if (pitch) parts.push(pitch);
    if (whisper) parts.push("whisper");
    if (accent) parts.push(accent);
    if (dialect) parts.push(dialect);
    return parts.join(", ");
  };

  const handleGenerate = async () => {
    if (!text.trim()) return;
    const instruct = buildInstruct();
    if (!instruct) return;

    clearGeneration();
    setGenerating(true);

    try {
      const blob = await api.voiceDesign({
        text: text.trim(),
        language: language || undefined,
        instruct,
        speed: settings.speed,
        duration: settings.duration || undefined,
        num_step: settings.num_step,
        guidance_scale: settings.guidance_scale,
        denoise: settings.denoise,
        postprocess_output: settings.postprocess_output,
      });
      const url = URL.createObjectURL(blob);
      setGeneratedAudio(url);
    } catch (e: any) {
      setGenerationError(e.message || "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const instruct = buildInstruct();
  const canGenerate = text.trim() && instruct && !generating;

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Voice Design</h2>
        <p className="text-sm text-surface-400 mt-1">
          Create custom voices by describing speaker attributes
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left column - Input */}
        <div className="space-y-4">
          {/* Text input */}
          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Text to Synthesize
            </label>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Enter the text you want to synthesize..."
              rows={4}
              className="input-field resize-none"
            />
          </div>

          {/* Voice attributes */}
          <div className="card space-y-3">
            <h3 className="text-sm font-medium text-white">Voice Attributes</h3>

            {/* Gender */}
            <div>
              <label className="text-xs text-surface-400 block mb-1">Gender</label>
              <div className="flex gap-2">
                {GENDER_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => setGender(gender === opt.value ? "" : opt.value)}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      gender === opt.value
                        ? "bg-primary-600 text-white"
                        : "bg-surface-700 text-surface-300 hover:bg-surface-600"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Age */}
            <div>
              <label className="text-xs text-surface-400 block mb-1">Age</label>
              <div className="flex flex-wrap gap-2">
                {AGE_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => setAge(age === opt.value ? "" : opt.value)}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      age === opt.value
                        ? "bg-primary-600 text-white"
                        : "bg-surface-700 text-surface-300 hover:bg-surface-600"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Pitch */}
            <div>
              <label className="text-xs text-surface-400 block mb-1">Pitch</label>
              <div className="flex flex-wrap gap-2">
                {PITCH_OPTIONS.map((opt) => (
                  <button
                    key={opt.value}
                    onClick={() => setPitch(pitch === opt.value ? "" : opt.value)}
                    className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                      pitch === opt.value
                        ? "bg-primary-600 text-white"
                        : "bg-surface-700 text-surface-300 hover:bg-surface-600"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Whisper */}
            <label className="flex items-center gap-2 text-xs text-surface-300 cursor-pointer">
              <input
                type="checkbox"
                checked={whisper}
                onChange={(e) => setWhisper(e.target.checked)}
                className="rounded border-surface-600"
              />
              Whisper Style
            </label>

            {/* Accent */}
            <div>
              <label className="text-xs text-surface-400 block mb-1">
                English Accent (for English speech)
              </label>
              <select
                value={accent}
                onChange={(e) => {
                  setAccent(e.target.value);
                  if (e.target.value) setDialect("");
                }}
                className="input-field text-sm"
              >
                <option value="">None</option>
                {ACCENT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Dialect */}
            <div>
              <label className="text-xs text-surface-400 block mb-1">
                Chinese Dialect (for Chinese speech)
              </label>
              <select
                value={dialect}
                onChange={(e) => {
                  setDialect(e.target.value);
                  if (e.target.value) setAccent("");
                }}
                className="input-field text-sm"
              >
                <option value="">None</option>
                {DIALECT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Instruct preview */}
          {instruct && (
            <div className="p-2 bg-surface-800 rounded-lg">
              <span className="text-xs text-surface-400">Instruct: </span>
              <span className="text-xs text-primary-300 font-mono">{instruct}</span>
            </div>
          )}

          {/* Language */}
          <LanguageSelect value={language} onChange={setLanguage} />

          {/* Settings */}
          <GenerationSettings settings={settings} onChange={setSettings} />

          {/* Generate */}
          <button
            onClick={handleGenerate}
            disabled={!canGenerate}
            className="btn-primary w-full flex items-center justify-center gap-2"
          >
            {generating ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Palette className="w-4 h-4" />
                Generate
              </>
            )}
          </button>
        </div>

        {/* Right column - Output */}
        <div className="space-y-4">
          {generationError && (
            <div className="flex items-start gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
              <AlertCircle className="w-4 h-4 text-red-400 mt-0.5 shrink-0" />
              <p className="text-xs text-red-300">{generationError}</p>
            </div>
          )}

          <AudioPlayer audioUrl={generatedAudioUrl} autoPlay label="Designed Voice Output" />

          {!generatedAudioUrl && !generationError && (
            <div className="card flex flex-col items-center justify-center py-12 text-center">
              <Palette className="w-10 h-10 text-surface-600 mb-3" />
              <p className="text-sm text-surface-400">
                Designed voice will appear here
              </p>
              <p className="text-xs text-surface-500 mt-1">
                Select attributes and enter text to generate
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
