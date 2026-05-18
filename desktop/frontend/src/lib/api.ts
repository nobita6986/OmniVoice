/**
 * API client for communicating with the OmniVoice backend server.
 */

const BASE_URL = "http://127.0.0.1:9721";

// ═══════════════════════════════════════════════════════
// Types
// ═══════════════════════════════════════════════════════

export interface EngineStatus {
  model_loaded: boolean;
  device: string;
  dtype: string;
  gpu_memory_allocated_mb: number | null;
  gpu_memory_total_mb: number | null;
  num_cached_voices: number;
  asr_loaded: boolean;
}

export interface VoiceProfile {
  id: string;
  name: string;
  language: string | null;
  ref_text: string | null;
  created_at: number;
  tags: string[];
}

export interface LanguageInfo {
  code: string;
  name: string;
}

export interface VoiceDesignOptions {
  gender: { en: string[]; zh: string[] };
  age: { en: string[]; zh: string[] };
  pitch: { en: string[]; zh: string[] };
  style: { en: string[]; zh: string[] };
  accent: string[];
  dialect: string[];
}

export interface GenerationParams {
  text: string;
  language?: string | null;
  speed?: number;
  duration?: number | null;
  num_step?: number;
  guidance_scale?: number;
  denoise?: boolean;
  postprocess_output?: boolean;
}

export interface VoiceCloneParams extends GenerationParams {
  voice_id?: string;
  ref_text?: string | null;
}

export interface VoiceDesignParams extends GenerationParams {
  instruct: string;
}

// ═══════════════════════════════════════════════════════
// API Client
// ═══════════════════════════════════════════════════════

class ApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options?: RequestInit
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(
        errorData.detail || `API Error: ${response.status} ${response.statusText}`
      );
    }

    return response.json();
  }

  // ─── System ──────────────────────────────────────────

  async getHealth(): Promise<{ status: string }> {
    return this.request("/api/v1/system/health");
  }

  async getStatus(): Promise<EngineStatus> {
    return this.request("/api/v1/system/status");
  }

  async loadModel(params?: {
    model_path?: string;
    device?: string;
    load_asr?: boolean;
  }): Promise<{ message: string; device: string }> {
    return this.request("/api/v1/system/load-model", {
      method: "POST",
      body: JSON.stringify(params || {}),
    });
  }

  async unloadModel(): Promise<{ message: string }> {
    return this.request("/api/v1/system/unload-model", { method: "POST" });
  }

  async loadAsr(model_path?: string): Promise<{ message: string }> {
    const url = model_path
      ? `/api/v1/system/load-asr?model_path=${encodeURIComponent(model_path)}`
      : "/api/v1/system/load-asr";
    return this.request(url, { method: "POST" });
  }

  async getLanguages(): Promise<LanguageInfo[]> {
    return this.request("/api/v1/system/languages");
  }

  async getVoiceDesignOptions(): Promise<VoiceDesignOptions> {
    return this.request("/api/v1/system/voice-design-options");
  }

  // ─── Synthesis ───────────────────────────────────────

  async synthesize(params: GenerationParams): Promise<Blob> {
    const response = await fetch(`${this.baseUrl}/api/v1/synthesize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Synthesis failed");
    }

    return response.blob();
  }

  async voiceClone(
    params: VoiceCloneParams,
    refAudioFile?: File
  ): Promise<Blob> {
    const formData = new FormData();
    formData.append("text", params.text);
    if (params.language) formData.append("language", params.language);
    if (params.voice_id) formData.append("voice_id", params.voice_id);
    if (params.ref_text) formData.append("ref_text", params.ref_text);
    if (refAudioFile) formData.append("ref_audio", refAudioFile);
    formData.append("speed", String(params.speed || 1.0));
    if (params.duration) formData.append("duration", String(params.duration));
    formData.append("num_step", String(params.num_step || 32));
    formData.append("guidance_scale", String(params.guidance_scale || 2.0));
    formData.append("denoise", String(params.denoise !== false));
    formData.append("postprocess_output", String(params.postprocess_output !== false));

    const response = await fetch(`${this.baseUrl}/api/v1/clone`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Voice clone failed");
    }

    return response.blob();
  }

  async voiceDesign(params: VoiceDesignParams): Promise<Blob> {
    const response = await fetch(`${this.baseUrl}/api/v1/design`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Voice design failed");
    }

    return response.blob();
  }

  // ─── Voices ──────────────────────────────────────────

  async listVoices(): Promise<VoiceProfile[]> {
    return this.request("/api/v1/voices");
  }

  async getVoice(voiceId: string): Promise<VoiceProfile> {
    return this.request(`/api/v1/voices/${voiceId}`);
  }

  async createVoice(
    name: string,
    refAudio: File,
    options?: { ref_text?: string; language?: string; tags?: string }
  ): Promise<VoiceProfile> {
    const formData = new FormData();
    formData.append("name", name);
    formData.append("ref_audio", refAudio);
    if (options?.ref_text) formData.append("ref_text", options.ref_text);
    if (options?.language) formData.append("language", options.language);
    if (options?.tags) formData.append("tags", options.tags);

    const response = await fetch(`${this.baseUrl}/api/v1/voices`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || "Create voice failed");
    }

    return response.json();
  }

  async deleteVoice(voiceId: string): Promise<void> {
    await this.request(`/api/v1/voices/${voiceId}`, { method: "DELETE" });
  }

  getVoiceAudioUrl(voiceId: string): string {
    return `${this.baseUrl}/api/v1/voices/${voiceId}/audio`;
  }
}

// Singleton instance
export const api = new ApiClient();
export default api;
