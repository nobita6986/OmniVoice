/**
 * Zustand store for engine state management.
 */

import { create } from "zustand";
import { api, EngineStatus, LanguageInfo, VoiceDesignOptions } from "@/lib/api";

interface EngineState {
  // Connection & status
  connected: boolean;
  status: EngineStatus | null;
  loading: boolean;
  error: string | null;

  // Languages
  languages: LanguageInfo[];
  voiceDesignOptions: VoiceDesignOptions | null;

  // Actions
  checkConnection: () => Promise<boolean>;
  fetchStatus: () => Promise<void>;
  fetchLanguages: () => Promise<void>;
  fetchVoiceDesignOptions: () => Promise<void>;
  loadModel: (params?: { model_path?: string; device?: string }) => Promise<void>;
  unloadModel: () => Promise<void>;
  clearError: () => void;
}

export const useEngineStore = create<EngineState>((set, get) => ({
  connected: false,
  status: null,
  loading: false,
  error: null,
  languages: [],
  voiceDesignOptions: null,

  checkConnection: async () => {
    try {
      await api.getHealth();
      set({ connected: true, error: null });
      return true;
    } catch {
      set({ connected: false });
      return false;
    }
  },

  fetchStatus: async () => {
    try {
      const status = await api.getStatus();
      set({ status, connected: true, error: null });
    } catch (e) {
      set({ connected: false, error: "Cannot connect to engine" });
    }
  },

  fetchLanguages: async () => {
    try {
      const languages = await api.getLanguages();
      set({ languages });
    } catch (e) {
      console.error("Failed to fetch languages:", e);
    }
  },

  fetchVoiceDesignOptions: async () => {
    try {
      const options = await api.getVoiceDesignOptions();
      set({ voiceDesignOptions: options });
    } catch (e) {
      console.error("Failed to fetch voice design options:", e);
    }
  },

  loadModel: async (params) => {
    set({ loading: true, error: null });
    try {
      await api.loadModel(params);
      await get().fetchStatus();
      set({ loading: false });
    } catch (e: any) {
      set({ loading: false, error: e.message || "Failed to load model" });
    }
  },

  unloadModel: async () => {
    try {
      await api.unloadModel();
      await get().fetchStatus();
    } catch (e: any) {
      set({ error: e.message });
    }
  },

  clearError: () => set({ error: null }),
}));
