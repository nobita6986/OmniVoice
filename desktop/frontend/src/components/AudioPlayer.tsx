import { useEffect } from "react";
import { Play, Pause, Square, Download } from "lucide-react";
import { useAudioPlayer } from "@/hooks/useAudioPlayer";

interface AudioPlayerProps {
  audioUrl: string | null;
  autoPlay?: boolean;
  showDownload?: boolean;
  label?: string;
}

function formatTime(seconds: number): string {
  if (!seconds || !isFinite(seconds)) return "0:00";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export default function AudioPlayer({
  audioUrl,
  autoPlay = false,
  showDownload = true,
  label = "Generated Audio",
}: AudioPlayerProps) {
  const { isPlaying, currentTime, duration, progress, loadAudio, toggle, stop, seek } =
    useAudioPlayer();

  useEffect(() => {
    if (audioUrl) {
      loadAudio(audioUrl);
      if (autoPlay) {
        // Small delay to ensure audio is loaded
        setTimeout(() => toggle(), 100);
      }
    }
  }, [audioUrl, autoPlay, loadAudio, toggle]);

  if (!audioUrl) return null;

  const handleProgressClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const p = (e.clientX - rect.left) / rect.width;
    seek(Math.max(0, Math.min(1, p)));
  };

  const handleDownload = () => {
    const a = document.createElement("a");
    a.href = audioUrl;
    a.download = `omnivoice_${Date.now()}.wav`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-surface-400 font-medium">{label}</span>
        <span className="text-xs text-surface-500">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
      </div>

      {/* Progress bar */}
      <div
        className="h-1.5 bg-surface-700 rounded-full cursor-pointer mb-3 group"
        onClick={handleProgressClick}
      >
        <div
          className="h-full bg-primary-500 rounded-full relative transition-all"
          style={{ width: `${progress * 100}%` }}
        >
          <div className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 bg-primary-400 rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
      </div>

      {/* Controls */}
      <div className="flex items-center gap-2">
        <button
          onClick={toggle}
          className="w-8 h-8 flex items-center justify-center rounded-full bg-primary-600 hover:bg-primary-500 transition-colors"
        >
          {isPlaying ? (
            <Pause className="w-3.5 h-3.5 text-white" />
          ) : (
            <Play className="w-3.5 h-3.5 text-white ml-0.5" />
          )}
        </button>
        <button
          onClick={stop}
          className="w-7 h-7 flex items-center justify-center rounded-full bg-surface-700 hover:bg-surface-600 transition-colors"
        >
          <Square className="w-3 h-3 text-surface-300" />
        </button>

        {showDownload && (
          <button
            onClick={handleDownload}
            className="ml-auto w-7 h-7 flex items-center justify-center rounded-full bg-surface-700 hover:bg-surface-600 transition-colors"
            title="Download WAV"
          >
            <Download className="w-3 h-3 text-surface-300" />
          </button>
        )}
      </div>
    </div>
  );
}
