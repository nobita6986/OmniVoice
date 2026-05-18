import { useWebSocket } from "@/hooks/useWebSocket";
import { Loader2, Zap } from "lucide-react";

export default function GenerationProgress() {
  const { progress } = useWebSocket();

  if (!progress) return null;

  const { current_step, total_steps, progress_percent, elapsed_seconds, estimated_remaining_seconds } = progress;

  return (
    <div className="card border-primary-700/50 bg-primary-950/30">
      <div className="flex items-center gap-2 mb-2">
        <Loader2 className="w-3.5 h-3.5 text-primary-400 animate-spin" />
        <span className="text-xs font-medium text-primary-300">
          Generating... Step {current_step}/{total_steps}
        </span>
        <span className="ml-auto text-xs text-surface-400">
          {elapsed_seconds.toFixed(1)}s elapsed
        </span>
      </div>

      {/* Progress bar */}
      <div className="h-2 bg-surface-800 rounded-full overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-primary-600 to-primary-400 rounded-full transition-all duration-300"
          style={{ width: `${progress_percent}%` }}
        />
      </div>

      <div className="flex justify-between mt-1.5">
        <span className="text-[10px] text-surface-500">
          {progress_percent.toFixed(0)}%
        </span>
        {estimated_remaining_seconds > 0 && (
          <span className="text-[10px] text-surface-500 flex items-center gap-1">
            <Zap className="w-2.5 h-2.5" />
            ~{estimated_remaining_seconds.toFixed(1)}s remaining
          </span>
        )}
      </div>
    </div>
  );
}
