import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";

export interface GenSettings {
  num_step: number;
  guidance_scale: number;
  speed: number;
  duration: number | null;
  denoise: boolean;
  postprocess_output: boolean;
}

interface GenerationSettingsProps {
  settings: GenSettings;
  onChange: (settings: GenSettings) => void;
}

export default function GenerationSettings({
  settings,
  onChange,
}: GenerationSettingsProps) {
  const [expanded, setExpanded] = useState(false);

  const update = (key: keyof GenSettings, value: any) => {
    onChange({ ...settings, [key]: value });
  };

  return (
    <div className="border border-surface-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-3 py-2 bg-surface-800/50 hover:bg-surface-800 transition-colors"
      >
        <span className="text-xs font-medium text-surface-300">
          Generation Settings
        </span>
        {expanded ? (
          <ChevronUp className="w-3.5 h-3.5 text-surface-400" />
        ) : (
          <ChevronDown className="w-3.5 h-3.5 text-surface-400" />
        )}
      </button>

      {expanded && (
        <div className="p-3 space-y-3 bg-surface-800/30">
          {/* Speed */}
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-surface-400">Speed</span>
              <span className="text-surface-300">{settings.speed.toFixed(2)}x</span>
            </div>
            <input
              type="range"
              min="0.5"
              max="2.0"
              step="0.05"
              value={settings.speed}
              onChange={(e) => update("speed", parseFloat(e.target.value))}
              className="w-full h-1.5 bg-surface-700 rounded-full appearance-none cursor-pointer"
            />
          </div>

          {/* Steps */}
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-surface-400">Inference Steps</span>
              <span className="text-surface-300">{settings.num_step}</span>
            </div>
            <input
              type="range"
              min="4"
              max="64"
              step="1"
              value={settings.num_step}
              onChange={(e) => update("num_step", parseInt(e.target.value))}
              className="w-full h-1.5 bg-surface-700 rounded-full appearance-none cursor-pointer"
            />
          </div>

          {/* Guidance Scale */}
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span className="text-surface-400">Guidance Scale (CFG)</span>
              <span className="text-surface-300">
                {settings.guidance_scale.toFixed(1)}
              </span>
            </div>
            <input
              type="range"
              min="0"
              max="5"
              step="0.1"
              value={settings.guidance_scale}
              onChange={(e) =>
                update("guidance_scale", parseFloat(e.target.value))
              }
              className="w-full h-1.5 bg-surface-700 rounded-full appearance-none cursor-pointer"
            />
          </div>

          {/* Duration */}
          <div>
            <label className="text-xs text-surface-400 block mb-1">
              Duration (seconds, leave empty for auto)
            </label>
            <input
              type="number"
              min="0.1"
              max="300"
              step="0.1"
              placeholder="Auto"
              value={settings.duration || ""}
              onChange={(e) =>
                update("duration", e.target.value ? parseFloat(e.target.value) : null)
              }
              className="input-field text-sm"
            />
          </div>

          {/* Checkboxes */}
          <div className="flex gap-4">
            <label className="flex items-center gap-2 text-xs text-surface-300 cursor-pointer">
              <input
                type="checkbox"
                checked={settings.denoise}
                onChange={(e) => update("denoise", e.target.checked)}
                className="rounded border-surface-600"
              />
              Denoise
            </label>
            <label className="flex items-center gap-2 text-xs text-surface-300 cursor-pointer">
              <input
                type="checkbox"
                checked={settings.postprocess_output}
                onChange={(e) => update("postprocess_output", e.target.checked)}
                className="rounded border-surface-600"
              />
              Post-process
            </label>
          </div>
        </div>
      )}
    </div>
  );
}
