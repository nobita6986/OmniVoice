import { useState } from "react";
import { RefreshCw, Cpu, HardDrive, Loader2 } from "lucide-react";
import { useEngineStore } from "@/store/engineStore";

export default function SettingsPage() {
  const { status, connected, loading, error, loadModel, unloadModel, fetchStatus } =
    useEngineStore();
  const [modelPath, setModelPath] = useState("");
  const [device, setDevice] = useState("auto");

  const handleLoadModel = async () => {
    await loadModel({
      model_path: modelPath || undefined,
      device: device !== "auto" ? device : undefined,
    });
  };

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Settings</h2>
        <p className="text-sm text-surface-400 mt-1">
          Engine configuration and model management
        </p>
      </div>

      {/* Engine Status */}
      <div className="card space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-medium text-white flex items-center gap-2">
            <Cpu className="w-4 h-4 text-primary-400" />
            Engine Status
          </h3>
          <button onClick={fetchStatus} className="btn-secondary text-xs flex items-center gap-1">
            <RefreshCw className="w-3 h-3" />
            Refresh
          </button>
        </div>

        {status ? (
          <div className="grid grid-cols-2 gap-3">
            <div className="p-2 bg-surface-800 rounded">
              <p className="text-[10px] text-surface-500 uppercase">Status</p>
              <p className={`text-sm font-medium ${status.model_loaded ? "text-green-400" : "text-yellow-400"}`}>
                {status.model_loaded ? "Model Loaded" : "Not Loaded"}
              </p>
            </div>
            <div className="p-2 bg-surface-800 rounded">
              <p className="text-[10px] text-surface-500 uppercase">Device</p>
              <p className="text-sm font-medium text-white">{status.device.toUpperCase()}</p>
            </div>
            <div className="p-2 bg-surface-800 rounded">
              <p className="text-[10px] text-surface-500 uppercase">Dtype</p>
              <p className="text-sm font-medium text-white">{status.dtype}</p>
            </div>
            <div className="p-2 bg-surface-800 rounded">
              <p className="text-[10px] text-surface-500 uppercase">Cached Voices</p>
              <p className="text-sm font-medium text-white">{status.num_cached_voices}</p>
            </div>
            {status.gpu_memory_allocated_mb && (
              <>
                <div className="p-2 bg-surface-800 rounded">
                  <p className="text-[10px] text-surface-500 uppercase">GPU Used</p>
                  <p className="text-sm font-medium text-white">
                    {status.gpu_memory_allocated_mb.toFixed(0)} MB
                  </p>
                </div>
                <div className="p-2 bg-surface-800 rounded">
                  <p className="text-[10px] text-surface-500 uppercase">GPU Total</p>
                  <p className="text-sm font-medium text-white">
                    {status.gpu_memory_total_mb?.toFixed(0)} MB
                  </p>
                </div>
              </>
            )}
            <div className="p-2 bg-surface-800 rounded">
              <p className="text-[10px] text-surface-500 uppercase">ASR (Whisper)</p>
              <p className={`text-sm font-medium ${status.asr_loaded ? "text-green-400" : "text-surface-400"}`}>
                {status.asr_loaded ? "Loaded" : "Not Loaded"}
              </p>
            </div>
          </div>
        ) : (
          <p className="text-sm text-surface-400">
            {connected ? "Fetching status..." : "Cannot connect to engine"}
          </p>
        )}
      </div>

      {/* Model Management */}
      <div className="card space-y-3">
        <h3 className="text-sm font-medium text-white flex items-center gap-2">
          <HardDrive className="w-4 h-4 text-primary-400" />
          Model Management
        </h3>

        <div>
          <label className="text-xs text-surface-400 block mb-1">Model Path</label>
          <input
            type="text"
            value={modelPath}
            onChange={(e) => setModelPath(e.target.value)}
            placeholder="Leave empty for default (~/.omnivoice/models/omnivoice)"
            className="input-field text-sm"
          />
        </div>

        <div>
          <label className="text-xs text-surface-400 block mb-1">Device</label>
          <select value={device} onChange={(e) => setDevice(e.target.value)} className="input-field text-sm">
            <option value="auto">Auto Detect</option>
            <option value="cuda">CUDA (NVIDIA GPU)</option>
            <option value="mps">MPS (Apple Silicon)</option>
            <option value="cpu">CPU</option>
          </select>
        </div>

        {error && (
          <p className="text-xs text-red-400 bg-red-500/10 p-2 rounded">{error}</p>
        )}

        <div className="flex gap-2">
          <button onClick={handleLoadModel} disabled={loading} className="btn-primary text-sm flex items-center gap-2">
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
            {loading ? "Loading..." : "Load Model"}
          </button>
          {status?.model_loaded && (
            <button onClick={unloadModel} className="btn-secondary text-sm">
              Unload Model
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
