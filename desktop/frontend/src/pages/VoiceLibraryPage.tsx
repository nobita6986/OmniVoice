import { useEffect, useRef, useState } from "react";
import { Library, Plus, Trash2, Upload } from "lucide-react";
import { useVoiceStore } from "@/store/voiceStore";
import api from "@/lib/api";

export default function VoiceLibraryPage() {
  const { voices, loadingVoices, fetchVoices, deleteVoice } = useVoiceStore();
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newFile, setNewFile] = useState<File | null>(null);
  const [newRefText, setNewRefText] = useState("");
  const [creating, setCreating] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetchVoices();
  }, [fetchVoices]);

  const handleCreate = async () => {
    if (!newName.trim() || !newFile) return;
    setCreating(true);
    try {
      await api.createVoice(newName.trim(), newFile, {
        ref_text: newRefText || undefined,
      });
      await fetchVoices();
      setShowCreate(false);
      setNewName("");
      setNewFile(null);
      setNewRefText("");
    } catch (e: any) {
      alert(e.message);
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Voice Library</h2>
          <p className="text-sm text-surface-400 mt-1">
            Saved voice profiles for instant reuse
          </p>
        </div>
        <button onClick={() => setShowCreate(!showCreate)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" />
          Add Voice
        </button>
      </div>

      {/* Create voice form */}
      {showCreate && (
        <div className="card space-y-3">
          <h3 className="text-sm font-medium text-white">Create Voice Profile</h3>
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Voice name (e.g. 'Sarah - Calm')"
            className="input-field text-sm"
          />
          <div
            onClick={() => fileRef.current?.click()}
            className="border-2 border-dashed border-surface-600 rounded-lg p-3 text-center cursor-pointer hover:border-primary-500 transition-colors"
          >
            <Upload className="w-4 h-4 text-surface-400 mx-auto mb-1" />
            <p className="text-xs text-surface-400">
              {newFile ? newFile.name : "Upload reference audio (3-10s)"}
            </p>
          </div>
          <input ref={fileRef} type="file" accept="audio/*" onChange={(e) => setNewFile(e.target.files?.[0] || null)} className="hidden" />
          <input
            type="text"
            value={newRefText}
            onChange={(e) => setNewRefText(e.target.value)}
            placeholder="Reference text (optional, auto-transcribed if empty)"
            className="input-field text-sm"
          />
          <div className="flex gap-2">
            <button onClick={handleCreate} disabled={!newName.trim() || !newFile || creating} className="btn-primary text-sm">
              {creating ? "Creating..." : "Create"}
            </button>
            <button onClick={() => setShowCreate(false)} className="btn-secondary text-sm">
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Voice list */}
      {voices.length === 0 && !loadingVoices ? (
        <div className="card flex flex-col items-center py-12">
          <Library className="w-10 h-10 text-surface-600 mb-3" />
          <p className="text-sm text-surface-400">No saved voices yet</p>
          <p className="text-xs text-surface-500 mt-1">Create a voice profile to reuse it across generations</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {voices.map((voice) => (
            <div key={voice.id} className="card flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-primary-600/20 flex items-center justify-center shrink-0">
                <Library className="w-4 h-4 text-primary-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">{voice.name}</p>
                <p className="text-xs text-surface-400 truncate">
                  {voice.ref_text || "No transcript"}
                </p>
                {voice.tags.length > 0 && (
                  <div className="flex gap-1 mt-1">
                    {voice.tags.map((tag) => (
                      <span key={tag} className="text-[10px] px-1.5 py-0.5 bg-surface-700 rounded text-surface-400">
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              <button
                onClick={() => deleteVoice(voice.id)}
                className="p-1.5 rounded hover:bg-red-500/20 text-surface-400 hover:text-red-400 transition-colors"
                title="Delete"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
