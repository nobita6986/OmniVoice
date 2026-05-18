/**
 * Zustand store for voice profiles and generation state.
 */

import { create } from "zustand";
import { api, VoiceProfile } from "@/lib/api";

interface VoiceState {
  // Voice library
  voices: VoiceProfile[];
  selectedVoiceId: string | null;
  loadingVoices: boolean;

  // Generation state
  generating: boolean;
  generatedAudioUrl: string | null;
  generationError: string | null;

  // Actions - Voices
  fetchVoices: () => Promise<void>;
  selectVoice: (voiceId: string | null) => void;
  createVoice: (
    name: string,
    refAudio: File,
    options?: { ref_text?: string; language?: string; tags?: string }
  ) => Promise<VoiceProfile>;
  deleteVoice: (voiceId: string) => Promise<void>;

  // Actions - Generation
  setGenerating: (generating: boolean) => void;
  setGeneratedAudio: (url: string | null) => void;
  setGenerationError: (error: string | null) => void;
  clearGeneration: () => void;
}

export const useVoiceStore = create<VoiceState>((set, get) => ({
  voices: [],
  selectedVoiceId: null,
  loadingVoices: false,
  generating: false,
  generatedAudioUrl: null,
  generationError: null,

  fetchVoices: async () => {
    set({ loadingVoices: true });
    try {
      const voices = await api.listVoices();
      set({ voices, loadingVoices: false });
    } catch (e) {
      console.error("Failed to fetch voices:", e);
      set({ loadingVoices: false });
    }
  },

  selectVoice: (voiceId) => set({ selectedVoiceId: voiceId }),

  createVoice: async (name, refAudio, options) => {
    const voice = await api.createVoice(name, refAudio, options);
    await get().fetchVoices();
    return voice;
  },

  deleteVoice: async (voiceId) => {
    await api.deleteVoice(voiceId);
    if (get().selectedVoiceId === voiceId) {
      set({ selectedVoiceId: null });
    }
    await get().fetchVoices();
  },

  setGenerating: (generating) => set({ generating }),
  setGeneratedAudio: (url) => set({ generatedAudioUrl: url }),
  setGenerationError: (error) => set({ generationError: error }),

  clearGeneration: () => {
    const prevUrl = get().generatedAudioUrl;
    if (prevUrl) URL.revokeObjectURL(prevUrl);
    set({ generatedAudioUrl: null, generationError: null });
  },
}));
