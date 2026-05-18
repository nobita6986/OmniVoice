"""
Synthesis API routes - Voice Clone, Voice Design, Auto Voice, Batch.
"""

import io
import logging
import time
from typing import Optional

import numpy as np
import soundfile as sf
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from ..models import (
    BatchSynthesizeRequest,
    GenerationResponse,
    SynthesizeRequest,
    VoiceCloneRequest,
    VoiceDesignRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["synthesis"])


def get_engine():
    """Get the engine instance (injected at server startup)."""
    from ...server import engine

    return engine


def _audio_to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
    """Convert numpy audio array to WAV bytes."""
    buf = io.BytesIO()
    sf.write(buf, audio, sample_rate, format="WAV", subtype="PCM_16")
    buf.seek(0)
    return buf.getvalue()


def _audio_response(audio: np.ndarray, sample_rate: int) -> StreamingResponse:
    """Create a streaming WAV response."""
    wav_bytes = _audio_to_wav_bytes(audio, sample_rate)
    return StreamingResponse(
        io.BytesIO(wav_bytes),
        media_type="audio/wav",
        headers={
            "Content-Disposition": "attachment; filename=output.wav",
            "X-Audio-Duration": str(len(audio) / sample_rate),
        },
    )


@router.post("/synthesize", response_class=StreamingResponse)
async def synthesize(request: SynthesizeRequest):
    """Basic text-to-speech synthesis (auto voice).

    Returns WAV audio as streaming response.
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        result = engine.generate(
            text=request.text,
            language=request.language,
            speed=request.speed,
            duration=request.duration,
            num_step=request.num_step,
            guidance_scale=request.guidance_scale,
            denoise=request.denoise,
            postprocess_output=request.postprocess_output,
            save_output=request.save_output,
        )
        return _audio_response(result.audio, result.sample_rate)
    except Exception as e:
        logger.error(f"Synthesis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clone", response_class=StreamingResponse)
async def voice_clone(
    text: str = Form(...),
    language: Optional[str] = Form(None),
    voice_id: Optional[str] = Form(None),
    ref_text: Optional[str] = Form(None),
    ref_audio: Optional[UploadFile] = File(None),
    speed: float = Form(1.0),
    duration: Optional[float] = Form(None),
    num_step: int = Form(32),
    guidance_scale: float = Form(2.0),
    denoise: bool = Form(True),
    postprocess_output: bool = Form(True),
    save_output: bool = Form(False),
):
    """Voice cloning - clone voice from reference audio or saved profile.

    Provide either:
    - voice_id: Use a saved voice profile
    - ref_audio: Upload reference audio file (3-10 seconds recommended)
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    if not voice_id and not ref_audio:
        raise HTTPException(
            status_code=400,
            detail="Either voice_id or ref_audio must be provided",
        )

    ref_audio_path = None

    # Save uploaded file temporarily
    if ref_audio and not voice_id:
        import tempfile

        suffix = "." + (ref_audio.filename.split(".")[-1] if ref_audio.filename else "wav")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        content = await ref_audio.read()
        tmp.write(content)
        tmp.flush()
        ref_audio_path = tmp.name

    try:
        result = engine.generate(
            text=text,
            language=language,
            voice_id=voice_id,
            ref_audio_path=ref_audio_path,
            ref_text=ref_text,
            speed=speed,
            duration=duration,
            num_step=num_step,
            guidance_scale=guidance_scale,
            denoise=denoise,
            postprocess_output=postprocess_output,
            save_output=save_output,
        )
        return _audio_response(result.audio, result.sample_rate)
    except Exception as e:
        logger.error(f"Voice clone error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup temp file
        if ref_audio_path:
            import os

            os.unlink(ref_audio_path)


@router.post("/design", response_class=StreamingResponse)
async def voice_design(request: VoiceDesignRequest):
    """Voice design - create custom voice from style instructions.

    Example instructs:
    - English: "male, british accent"
    - English: "female, young adult, high pitch"
    - Chinese: "男，四川话"
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        result = engine.generate(
            text=request.text,
            language=request.language,
            instruct=request.instruct,
            speed=request.speed,
            duration=request.duration,
            num_step=request.num_step,
            guidance_scale=request.guidance_scale,
            denoise=request.denoise,
            postprocess_output=request.postprocess_output,
            save_output=request.save_output,
        )
        return _audio_response(result.audio, result.sample_rate)
    except ValueError as e:
        # Invalid instruct string
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error(f"Voice design error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch")
async def batch_synthesize(request: BatchSynthesizeRequest):
    """Batch synthesis - generate multiple audio files.

    Returns a JSON response with generation metadata.
    Audio files are saved to the output directory.
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    results = []
    total_start = time.time()

    for i, item in enumerate(request.items):
        try:
            result = engine.generate(
                text=item.text,
                language=item.language,
                voice_id=request.voice_id,
                instruct=request.instruct,
                speed=item.speed,
                duration=item.duration,
                num_step=item.num_step,
                guidance_scale=item.guidance_scale,
                denoise=item.denoise,
                postprocess_output=item.postprocess_output,
                save_output=True,
            )
            results.append(
                GenerationResponse(
                    success=True,
                    duration_seconds=result.duration_seconds,
                    generation_time_seconds=result.generation_time_seconds,
                    rtf=result.generation_time_seconds / result.duration_seconds,
                )
            )
        except Exception as e:
            logger.error(f"Batch item {i} error: {e}")
            results.append(
                GenerationResponse(
                    success=False,
                    duration_seconds=0,
                    generation_time_seconds=0,
                    rtf=0,
                )
            )

    total_time = time.time() - total_start
    return {
        "total_items": len(request.items),
        "successful": sum(1 for r in results if r.success),
        "total_time_seconds": total_time,
        "results": results,
    }
