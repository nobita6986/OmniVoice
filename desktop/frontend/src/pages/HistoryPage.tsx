import { Clock } from "lucide-react";

export default function HistoryPage() {
  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">History</h2>
        <p className="text-sm text-surface-400 mt-1">
          Previous generation results
        </p>
      </div>

      <div className="card flex flex-col items-center py-12">
        <Clock className="w-10 h-10 text-surface-600 mb-3" />
        <p className="text-sm text-surface-400">No generation history yet</p>
        <p className="text-xs text-surface-500 mt-1">
          Generated audio files will be saved here when "Save Output" is enabled
        </p>
      </div>
    </div>
  );
}
