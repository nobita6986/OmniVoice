"""
System API routes - Engine status, model management, languages.
"""

import logging

from fastapi import APIRouter, HTTPException

from ..models import EngineStatusResponse, LanguageInfo, ModelLoadRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/system", tags=["system"])


def get_engine():
    from ...server import engine

    return engine


@router.get("/status", response_model=EngineStatusResponse)
async def get_status():
    """Get current engine status including GPU info and model state."""
    engine = get_engine()
    status = engine.get_status()
    return EngineStatusResponse(
        model_loaded=status.model_loaded,
        device=status.device,
        dtype=status.dtype,
        gpu_memory_allocated_mb=status.gpu_memory_allocated_mb,
        gpu_memory_total_mb=status.gpu_memory_total_mb,
        num_cached_voices=status.num_cached_voices,
        asr_loaded=status.asr_loaded,
    )


@router.post("/load-model")
async def load_model(request: ModelLoadRequest):
    """Load or reload the TTS model.

    This is typically called once at startup, but can be used
    to switch models or devices at runtime.
    """
    engine = get_engine()

    # Unload existing model if loaded
    if engine.is_loaded:
        engine.unload_model()

    try:
        engine.load_model(
            model_path=request.model_path,
            device=request.device,
            load_asr=request.load_asr,
            asr_model_path=request.asr_model_path,
        )
        return {
            "message": "Model loaded successfully",
            "device": engine.device,
            "dtype": str(engine.dtype),
        }
    except Exception as e:
        logger.error(f"Model load error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/unload-model")
async def unload_model():
    """Unload the model to free memory."""
    engine = get_engine()
    engine.unload_model()
    return {"message": "Model unloaded"}


@router.post("/load-asr")
async def load_asr(model_path: str = None):
    """Load the Whisper ASR model (for auto-transcription).

    This is lazy-loaded on demand, but can be pre-loaded here.
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="TTS model not loaded")

    try:
        engine.load_asr(model_path=model_path)
        return {"message": "ASR model loaded"}
    except Exception as e:
        logger.error(f"ASR load error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/languages", response_model=list[LanguageInfo])
async def list_languages():
    """Get all 600+ supported languages."""
    engine = get_engine()
    languages = engine.get_supported_languages()
    return [LanguageInfo(code=l["code"], name=l["name"]) for l in languages]


@router.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {"status": "ok"}


@router.get("/cache/stats")
async def cache_stats():
    """Get cache statistics."""
    engine = get_engine()
    return {
        "voice_prompts_cached": len(engine._voice_cache),
    }


@router.post("/cache/clear")
async def clear_cache():
    """Clear all caches."""
    engine = get_engine()
    engine._voice_cache.clear()
    return {"message": "Cache cleared"}


@router.get("/voice-design-options")
async def voice_design_options():
    """Get available voice design options (gender, age, pitch, etc.)."""
    return {
        "gender": {
            "en": ["male", "female"],
            "zh": ["男", "女"],
        },
        "age": {
            "en": ["child", "teenager", "young adult", "middle-aged", "elderly"],
            "zh": ["儿童", "少年", "青年", "中年", "老年"],
        },
        "pitch": {
            "en": ["very low pitch", "low pitch", "moderate pitch", "high pitch", "very high pitch"],
            "zh": ["极低音调", "低音调", "中音调", "高音调", "极高音调"],
        },
        "style": {
            "en": ["whisper"],
            "zh": ["耳语"],
        },
        "accent": [
            "american accent",
            "british accent",
            "australian accent",
            "chinese accent",
            "canadian accent",
            "indian accent",
            "korean accent",
            "portuguese accent",
            "russian accent",
            "japanese accent",
        ],
        "dialect": [
            "河南话",
            "陕西话",
            "四川话",
            "贵州话",
            "云南话",
            "桂林话",
            "济南话",
            "石家庄话",
            "甘肃话",
            "宁夏话",
            "青岛话",
            "东北话",
        ],
    }
