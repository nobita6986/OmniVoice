"""
Voice Library API routes - Manage saved voice profiles.
"""

import logging
import os
import tempfile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..models import CreateVoiceProfileRequest, VoiceProfileResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/voices", tags=["voices"])


def get_engine():
    from ...server import engine

    return engine


@router.get("", response_model=list[VoiceProfileResponse])
async def list_voices():
    """List all saved voice profiles."""
    engine = get_engine()
    profiles = engine.list_voice_profiles()
    return [
        VoiceProfileResponse(
            id=p.id,
            name=p.name,
            language=p.language,
            ref_text=p.ref_text,
            created_at=p.created_at,
            tags=p.tags,
        )
        for p in profiles
    ]


@router.get("/{voice_id}", response_model=VoiceProfileResponse)
async def get_voice(voice_id: str):
    """Get a specific voice profile."""
    engine = get_engine()
    profile = engine.get_voice_profile(voice_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Voice profile not found")
    return VoiceProfileResponse(
        id=profile.id,
        name=profile.name,
        language=profile.language,
        ref_text=profile.ref_text,
        created_at=profile.created_at,
        tags=profile.tags,
    )


@router.post("", response_model=VoiceProfileResponse)
async def create_voice(
    name: str = Form(...),
    ref_audio: UploadFile = File(...),
    ref_text: str = Form(None),
    language: str = Form(None),
    tags: str = Form(""),
):
    """Create a new voice profile from reference audio.

    The reference audio will be processed and the voice prompt
    will be pre-computed for instant reuse in future generations.

    Args:
        name: Display name for the voice.
        ref_audio: Reference audio file (WAV/MP3/FLAC, 3-10s recommended).
        ref_text: Transcript of the audio (auto-transcribed if empty).
        language: Language hint.
        tags: Comma-separated tags.
    """
    engine = get_engine()
    if not engine.is_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")

    # Save uploaded file temporarily
    suffix = "." + (ref_audio.filename.split(".")[-1] if ref_audio.filename else "wav")
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    content = await ref_audio.read()
    tmp.write(content)
    tmp.flush()
    tmp_path = tmp.name

    try:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        profile = engine.create_voice_profile(
            name=name,
            ref_audio_path=tmp_path,
            ref_text=ref_text if ref_text else None,
            language=language if language else None,
            tags=tag_list,
        )
        return VoiceProfileResponse(
            id=profile.id,
            name=profile.name,
            language=profile.language,
            ref_text=profile.ref_text,
            created_at=profile.created_at,
            tags=profile.tags,
        )
    except Exception as e:
        logger.error(f"Create voice error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.unlink(tmp_path)


@router.delete("/{voice_id}")
async def delete_voice(voice_id: str):
    """Delete a voice profile."""
    engine = get_engine()
    profile = engine.get_voice_profile(voice_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Voice profile not found")

    engine.delete_voice_profile(voice_id)
    return {"message": "Voice profile deleted", "id": voice_id}


@router.get("/{voice_id}/audio")
async def get_voice_audio(voice_id: str):
    """Get the reference audio of a voice profile."""
    engine = get_engine()
    profile = engine.get_voice_profile(voice_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Voice profile not found")

    if not os.path.exists(profile.ref_audio_path):
        raise HTTPException(status_code=404, detail="Reference audio file not found")

    return FileResponse(
        profile.ref_audio_path,
        media_type="audio/wav",
        filename=f"{profile.name}_ref.wav",
    )
