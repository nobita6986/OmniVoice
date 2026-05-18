import { NavLink } from "react-router-dom";
import {
  Mic,
  Palette,
  Library,
  Clock,
  Settings,
  Activity,
  Layers,
} from "lucide-react";
import { useEngineStore } from "@/store/engineStore";

const navItems = [
  { to: "/clone", label: "Voice Clone", icon: Mic },
  { to: "/design", label: "Voice Design", icon: Palette },
  { to: "/library", label: "Voice Library", icon: Library },
  { to: "/batch", label: "Batch Process", icon: Layers },
  { to: "/history", label: "History", icon: Clock },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar() {
  const { status, connected } = useEngineStore();

  return (
    <aside className="w-64 h-screen flex flex-col bg-surface-900/50 border-r border-surface-700/50">
      {/* Logo */}
      <div className="px-4 py-5 border-b border-surface-700/50">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center">
            <Mic className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-white">OmniVoice</h1>
            <p className="text-[10px] text-surface-400">Desktop v0.1.0</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              `sidebar-link ${isActive ? "active" : ""}`
            }
          >
            <item.icon className="w-4 h-4" />
            <span className="text-sm">{item.label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Status Footer */}
      <div className="px-4 py-3 border-t border-surface-700/50">
        <div className="flex items-center gap-2">
          <div
            className={`w-2 h-2 rounded-full ${
              connected && status?.model_loaded
                ? "bg-green-500"
                : connected
                ? "bg-yellow-500"
                : "bg-red-500"
            }`}
          />
          <span className="text-xs text-surface-400">
            {connected && status?.model_loaded
              ? `Ready (${status.device.toUpperCase()})`
              : connected
              ? "Model not loaded"
              : "Disconnected"}
          </span>
        </div>
        {status?.gpu_memory_allocated_mb && (
          <div className="mt-1 flex items-center gap-1">
            <Activity className="w-3 h-3 text-surface-500" />
            <span className="text-[10px] text-surface-500">
              VRAM: {status.gpu_memory_allocated_mb.toFixed(0)}MB /{" "}
              {status.gpu_memory_total_mb?.toFixed(0)}MB
            </span>
          </div>
        )}
      </div>
    </aside>
  );
}
