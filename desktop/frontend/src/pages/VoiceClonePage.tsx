import { useState, useRef } from "react";
import { Mic, Upload, Loader2, AlertCircle } from "lucide-react";
import api from "@/lib/api";
import { useVoiceStore } from "@/store/voiceStore";
import AudioPlayer from "@/components/AudioPlayer";
import LanguageSelect from "@/components/LanguageSelect";
import GenerationSettings, { GenSettings } from "@/components/GenerationSettings";

export default function VoiceClonePage() {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState("");
  const [refText, setRefText] = useState("");
  const [refAudioFile, setRefAudioFile] = useState<File | null>(null);
  const [refAudioUrl, setRefAudioUrl] = useState<string | null>(null);
  const [selectedVoiceId, setSelectedVoiceId] = useState<string | null>(null);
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
  const { voices } = useVoiceStore();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setRefAudioFile(file);
      setRefAudioUrl(URL.createObjectURL(file));
      setSelectedVoiceId(null);
    }
  };

  const handleGenerate = async () => {
    if (!text.trim()) return;
    if (!refAudioFile && !selectedVoiceId) return;

    clearGeneration();
    setGenerating(true);

    try {
      const blob = await api.voiceClone(
        {
          text: text.trim(),
          language: language || undefined,
          voice_id: selectedVoiceId || undefined,
          ref_text: refText || undefined,
          speed: settings.speed,
          duration: settings.duration || undefined,
          num_step: settings.num_step,
          guidance_scale: settings.guidance_scale,
          denoise: settings.denoise,
          postprocess_output: settings.postprocess_output,
        },
        refAudioFile || undefined
      );
      const url = URL.createObjectURL(blob);
      setGeneratedAudio(url);
    } catch (e: any) {
      setGenerationError(e.message || "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const canGenerate = text.trim() && (refAudioFile || selectedVoiceId) && !generating;

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Voice Clone</h2>
        <p className="text-sm text-surface-400 mt-1">
          Clone any voice from a reference audio (3-10 seconds recommended)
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
              rows={5}
              className="input-field resize-none"
            />
          </div>

          {/* Reference Audio */}
          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Reference Audio
            </label>

            {/* Upload button */}
            <div
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-surface-600 rounded-lg p-4 text-center cursor-pointer hover:border-primary-500 hover:bg-primary-500/5 transition-all"
            >
              <Upload className="w-5 h-5 text-surface-400 mx-auto mb-2" />
              <p className="text-xs text-surface-400">
                {refAudioFile
                  ? refAudioFile.name
                  : "Click to upload audio (WAV, MP3, FLAC)"}
              </p>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*"
              onChange={handleFileSelect}
              className="hidden"
            />

            {/* Preview uploaded audio */}
            {refAudioUrl && (
              <div className="mt-2">
                <audio src={refAudioUrl} controls className="w-full h-8" />
              </div>
            )}

            {/* Or select from library */}
            {voices.length > 0 && (
              <div className="mt-3">
                <label className="text-xs text-surface-400 block mb-1">
                  Or select from Voice Library:
                </label>
                <select
                  value={selectedVoiceId || ""}
                  onChange={(e) => {
                    setSelectedVoiceId(e.target.value || null);
                    if (e.target.value) {
                      setRefAudioFile(null);
                      setRefAudioUrl(null);
                    }
                  }}
                  className="input-field text-sm"
                >
                  <option value="">-- Upload new audio --</option>
                  {voices.map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {/* Ref text */}
          <div>
            <label className="block text-xs font-medium text-surface-300 mb-1.5">
              Reference Text (optional)
            </label>
            <input
              type="text"
              value={refText}
              onChange={(e) => setRefText(e.target.value)}
              placeholder="Transcript of the reference audio (auto-transcribed if empty)"
              className="input-field text-sm"
            />
          </div>

          {/* Language */}
          <LanguageSelect value={language} onChange={setLanguage} />

          {/* Settings */}
          <GenerationSettings settings={settings} onChange={setSettings} />

          {/* Generate button */}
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
                <Mic className="w-4 h-4" />
                Generate
              </>
            )}
          </button>
        </div>

        {/* Right column - Output */}
        <div className="space-y-4">
          {/* Error */}
          {generationError && (
            <div className="flex items-start gap-2 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
              <AlertCircle className="w-4 h-4 text-red-400 mt-0.5 shrink-0" />
              <p className="text-xs text-red-300">{generationError}</p>
            </div>
          )}

          {/* Generated Audio */}
          <AudioPlayer audioUrl={generatedAudioUrl} autoPlay label="Generated Audio" />

          {/* Empty state */}
          {!generatedAudioUrl && !generationError && (
            <div className="card flex flex-col items-center justify-center py-12 text-center">
              <Mic className="w-10 h-10 text-surface-600 mb-3" />
              <p className="text-sm text-surface-400">
                Generated audio will appear here
              </p>
              <p className="text-xs text-surface-500 mt-1">
                Upload reference audio and enter text to start
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
