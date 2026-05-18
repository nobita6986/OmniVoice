"""
Pydantic models for API request/response schemas.
"""

from typing import Optional

from pydantic import BaseModel, Field


# ═══════════════════════════════════════════════════════
# Request Models
# ═══════════════════════════════════════════════════════


class SynthesizeRequest(BaseModel):
    """Basic TTS synthesis request."""

    text: str = Field(..., min_length=1, max_length=10000, description="Text to synthesize")
    language: Optional[str] = Field(None, description="Language code or name (auto-detect if null)")
    speed: float = Field(1.0, ge=0.5, le=2.0, description="Speed factor")
    duration: Optional[float] = Field(None, ge=0.1, le=300.0, description="Fixed duration in seconds")
    num_step: int = Field(32, ge=4, le=64, description="Inference steps")
    guidance_scale: float = Field(2.0, ge=0.0, le=5.0, description="CFG guidance scale")
    denoise: bool = Field(True, description="Apply denoising")
    postprocess_output: bool = Field(True, description="Post-process output audio")
    save_output: bool = Field(False, description="Save to output directory")


class VoiceCloneRequest(BaseModel):
    """Voice cloning request."""

    text: str = Field(..., min_length=1, max_length=10000, description="Text to synthesize")
    language: Optional[str] = Field(None, description="Language code or name")
    voice_id: Optional[str] = Field(None, description="Saved voice profile ID")
    ref_text: Optional[str] = Field(None, description="Reference audio transcript")
    speed: float = Field(1.0, ge=0.5, le=2.0)
    duration: Optional[float] = Field(None, ge=0.1, le=300.0)
    num_step: int = Field(32, ge=4, le=64)
    guidance_scale: float = Field(2.0, ge=0.0, le=5.0)
    denoise: bool = Field(True)
    postprocess_output: bool = Field(True)
    save_output: bool = Field(False)


class VoiceDesignRequest(BaseModel):
    """Voice design request."""

    text: str = Field(..., min_length=1, max_length=10000, description="Text to synthesize")
    language: Optional[str] = Field(None, description="Language code or name")
    instruct: str = Field(..., description="Voice design instruction (e.g. 'male, british accent')")
    speed: float = Field(1.0, ge=0.5, le=2.0)
    duration: Optional[float] = Field(None, ge=0.1, le=300.0)
    num_step: int = Field(32, ge=4, le=64)
    guidance_scale: float = Field(2.0, ge=0.0, le=5.0)
    denoise: bool = Field(True)
    postprocess_output: bool = Field(True)
    save_output: bool = Field(False)


class BatchSynthesizeRequest(BaseModel):
    """Batch synthesis request."""

    items: list[SynthesizeRequest] = Field(..., max_length=50, description="List of synthesis requests")
    voice_id: Optional[str] = Field(None, description="Apply same voice to all items")
    instruct: Optional[str] = Field(None, description="Apply same instruct to all items")


class CreateVoiceProfileRequest(BaseModel):
    """Request to create a voice profile."""

    name: str = Field(..., min_length=1, max_length=100, description="Voice profile display name")
    ref_text: Optional[str] = Field(None, description="Reference audio transcript")
    language: Optional[str] = Field(None, description="Language hint")
    tags: list[str] = Field(default_factory=list, description="Tags for categorization")


class ModelLoadRequest(BaseModel):
    """Request to load/switch model."""

    model_path: Optional[str] = Field(None, description="Model path (uses default if null)")
    device: Optional[str] = Field(None, description="Device (auto-detect if null)")
    load_asr: bool = Field(False, description="Load Whisper ASR immediately")
    asr_model_path: Optional[str] = Field(None, description="ASR model path")


# ═══════════════════════════════════════════════════════
# Response Models
# ═══════════════════════════════════════════════════════


class GenerationResponse(BaseModel):
    """Response from a generation request."""

    success: bool
    duration_seconds: float = Field(description="Audio duration in seconds")
    generation_time_seconds: float = Field(description="Generation time in seconds")
    rtf: float = Field(description="Real-time factor (gen_time / audio_duration)")
    output_file: Optional[str] = Field(None, description="Path to saved file (if save_output=True)")


class VoiceProfileResponse(BaseModel):
    """Voice profile data."""

    id: str
    name: str
    language: Optional[str]
    ref_text: Optional[str]
    created_at: float
    tags: list[str]


class EngineStatusResponse(BaseModel):
    """Engine status information."""

    model_loaded: bool
    device: str
    dtype: str
    gpu_memory_allocated_mb: Optional[float]
    gpu_memory_total_mb: Optional[float]
    num_cached_voices: int
    asr_loaded: bool


class LanguageInfo(BaseModel):
    """Language information."""

    code: str
    name: str


class ErrorResponse(BaseModel):
    """Error response."""

    error: str
    detail: Optional[str] = None
