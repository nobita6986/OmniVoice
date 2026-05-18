import { Loader2 } from "lucide-react";
import { useVoiceStore } from "@/store/voiceStore";

export default function StatusBar() {
  const { generating } = useVoiceStore();

  if (!generating) return null;

  return (
    <div className="fixed bottom-0 left-64 right-0 h-8 bg-primary-900/80 border-t border-primary-700/50 flex items-center px-4 gap-2 backdrop-blur-sm z-50">
      <Loader2 className="w-3.5 h-3.5 text-primary-400 animate-spin" />
      <span className="text-xs text-primary-200">Generating audio...</span>
    </div>
  );
}
