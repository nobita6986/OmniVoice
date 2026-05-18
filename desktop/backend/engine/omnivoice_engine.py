"""
OmniVoice Engine - Core AI wrapper for desktop application.

Manages model lifecycle, voice prompt caching, and generation.
Designed to be loaded once at startup and serve requests via FastAPI.
"""

import json
import logging
import os
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf
import torch

logger = logging.getLogger(__name__)


@dataclass
class VoiceProfile:
    """Saved voice profile metadata."""

    id: str
    name: str
    language: Optional[str]
    ref_audio_path: str
    ref_text: Optional[str]
    created_at: float
    tags: list[str]


@dataclass
class GenerationResult:
    """Result of a generation request."""

    audio: np.ndarray
    sample_rate: int
    duration_seconds: float
    generation_time_seconds: float


@dataclass
class EngineStatus:
    """Current engine status."""

    model_loaded: bool
    device: str
    dtype: str
    gpu_memory_allocated_mb: Optional[float]
    gpu_memory_total_mb: Optional[float]
    num_cached_voices: int
    asr_loaded: bool


class OmniVoiceEngine:
    """Singleton engine wrapping the OmniVoice model for desktop use.

    Features:
    - One-time model loading with warm-up
    - Voice prompt caching for instant reuse
    - Voice library management (save/load/delete)
    - Lazy ASR loading (Whisper)
    - Hardware auto-detection (CUDA > MPS > CPU)
    """

    def __init__(self, data_dir: str = None):
        self.model = None
        self.device: str = "cpu"
        self.dtype = torch.float16
        self.is_loaded: bool = False
        self._voice_cache: dict = {}  # voice_id -> VoiceClonePrompt
        self._voice_profiles: dict[str, VoiceProfile] = {}

        # Setup data directories
        if data_dir is None:
            data_dir = os.path.expanduser("~/.omnivoice")
        self.data_dir = Path(data_dir)
        self.models_dir = self.data_dir / "models"
        self.voices_dir = self.data_dir / "voices"
        self.output_dir = self.data_dir / "output"
        self.logs_dir = self.data_dir / "logs"

        # Create directories
        for d in [self.models_dir, self.voices_dir, self.output_dir, self.logs_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # Load voice profiles manifest
        self._load_voice_manifest()

    def detect_device(self) -> str:
        """Auto-detect best available compute device."""
        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            logger.info(f"CUDA device detected: {device_name}")
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            logger.info("Apple MPS device detected")
            return "mps"
        logger.info("No GPU detected, using CPU")
        return "cpu"

    def load_model(
        self,
        model_path: str = None,
        device: str = None,
        load_asr: bool = False,
        asr_model_path: str = None,
    ) -> None:
        """Load the OmniVoice model into memory.

        Args:
            model_path: Local path to model weights, or HuggingFace repo ID.
            device: Compute device (auto-detected if None).
            load_asr: Whether to load Whisper ASR immediately.
            asr_model_path: Path to Whisper model.
        """
        from omnivoice import OmniVoice

        self.device = device or self.detect_device()

        # Resolve model path
        if model_path is None:
            local_model = self.models_dir / "omnivoice"
            if local_model.exists():
                model_path = str(local_model)
            else:
                model_path = "k2-fsa/OmniVoice"

        logger.info(f"Loading OmniVoice model from: {model_path}")
        logger.info(f"Device: {self.device}, dtype: {self.dtype}")

        start_time = time.time()

        self.model = OmniVoice.from_pretrained(
            model_path,
            device_map=self.device,
            dtype=self.dtype,
            load_asr=load_asr,
            asr_model_name=asr_model_path or "openai/whisper-large-v3-turbo",
        )

        elapsed = time.time() - start_time
        logger.info(f"Model loaded in {elapsed:.1f}s")

        self.is_loaded = True

        # Reload voice prompt cache from saved profiles
        self._reload_voice_cache()

    def unload_model(self) -> None:
        """Unload model to free memory."""
        if self.model is not None:
            del self.model
            self.model = None
            self._voice_cache.clear()
            if self.device == "cuda":
                torch.cuda.empty_cache()
            self.is_loaded = False
            logger.info("Model unloaded")

    def generate(
        self,
        text: str,
        language: str = None,
        voice_id: str = None,
        ref_audio_path: str = None,
        ref_text: str = None,
        instruct: str = None,
        speed: float = 1.0,
        duration: float = None,
        num_step: int = 32,
        guidance_scale: float = 2.0,
        denoise: bool = True,
        postprocess_output: bool = True,
        save_output: bool = False,
        output_filename: str = None,
    ) -> GenerationResult:
        """Generate speech audio.

        Supports three modes:
        1. Voice Clone: provide voice_id (cached) or ref_audio_path
        2. Voice Design: provide instruct string
        3. Auto Voice: provide only text

        Args:
            text: Text to synthesize.
            language: Language code or name (None for auto-detect).
            voice_id: ID of a saved voice profile.
            ref_audio_path: Path to reference audio for cloning.
            ref_text: Transcript of reference audio.
            instruct: Voice design instruction string.
            speed: Speed factor (1.0 = normal).
            duration: Fixed output duration in seconds.
            num_step: Inference steps (4-64, default 32).
            guidance_scale: CFG guidance scale.
            denoise: Whether to apply denoising.
            postprocess_output: Whether to post-process output.
            save_output: Whether to save to output directory.
            output_filename: Custom output filename.

        Returns:
            GenerationResult with audio data and metadata.
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        from omnivoice import OmniVoiceGenerationConfig

        gen_config = OmniVoiceGenerationConfig(
            num_step=num_step,
            guidance_scale=guidance_scale,
            denoise=denoise,
            postprocess_output=postprocess_output,
        )

        kwargs = dict(
            text=text,
            language=language if language and language.lower() != "auto" else None,
            generation_config=gen_config,
        )

        # Voice clone from cache
        if voice_id and voice_id in self._voice_cache:
            kwargs["voice_clone_prompt"] = self._voice_cache[voice_id]
        elif ref_audio_path:
            kwargs["ref_audio"] = ref_audio_path
            kwargs["ref_text"] = ref_text

        # Voice design
        if instruct and instruct.strip():
            kwargs["instruct"] = instruct.strip()

        # Speed/duration
        if speed and speed != 1.0:
            kwargs["speed"] = speed
        if duration and duration > 0:
            kwargs["duration"] = duration

        # Generate
        start_time = time.time()
        audios = self.model.generate(**kwargs)
        gen_time = time.time() - start_time

        audio = audios[0]
        sr = self.model.sampling_rate
        audio_duration = len(audio) / sr

        logger.info(
            f"Generated {audio_duration:.1f}s audio in {gen_time:.2f}s "
            f"(RTF: {gen_time/audio_duration:.3f})"
        )

        # Save to output directory if requested
        if save_output:
            if output_filename is None:
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                output_filename = f"{timestamp}_{uuid.uuid4().hex[:8]}.wav"
            output_path = self.output_dir / output_filename
            sf.write(str(output_path), audio, sr)
            logger.info(f"Saved output to: {output_path}")

        return GenerationResult(
            audio=audio,
            sample_rate=sr,
            duration_seconds=audio_duration,
            generation_time_seconds=gen_time,
        )

    # -------------------------------------------------------------------
    # Voice Library Management
    # -------------------------------------------------------------------

    def create_voice_profile(
        self,
        name: str,
        ref_audio_path: str,
        ref_text: str = None,
        language: str = None,
        tags: list[str] = None,
    ) -> VoiceProfile:
        """Create and save a voice profile for reuse.

        Pre-computes the VoiceClonePrompt and caches it.

        Args:
            name: Display name for the voice.
            ref_audio_path: Path to reference audio file.
            ref_text: Transcript (auto-transcribed if None).
            language: Language hint.
            tags: Optional tags for categorization.

        Returns:
            Created VoiceProfile.
        """
        if not self.is_loaded:
            raise RuntimeError("Model not loaded.")

        voice_id = uuid.uuid4().hex[:12]
        voice_dir = self.voices_dir / voice_id
        voice_dir.mkdir(parents=True, exist_ok=True)

        # Copy reference audio
        import shutil

        saved_audio_path = voice_dir / "ref_audio.wav"
        shutil.copy2(ref_audio_path, str(saved_audio_path))

        # Create voice clone prompt
        prompt = self.model.create_voice_clone_prompt(
            ref_audio=ref_audio_path,
            ref_text=ref_text,
        )

        # Save prompt tensor
        prompt_path = voice_dir / "prompt.pt"
        torch.save(
            {
                "ref_audio_tokens": prompt.ref_audio_tokens.cpu(),
                "ref_text": prompt.ref_text,
                "ref_rms": prompt.ref_rms,
            },
            str(prompt_path),
        )

        # Create profile
        profile = VoiceProfile(
            id=voice_id,
            name=name,
            language=language,
            ref_audio_path=str(saved_audio_path),
            ref_text=prompt.ref_text,  # Use transcribed text
            created_at=time.time(),
            tags=tags or [],
        )

        # Save metadata
        meta_path = voice_dir / "metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(asdict(profile), f, ensure_ascii=False, indent=2)

        # Update cache and manifest
        self._voice_cache[voice_id] = prompt
        self._voice_profiles[voice_id] = profile
        self._save_voice_manifest()

        logger.info(f"Voice profile created: {name} ({voice_id})")
        return profile

    def delete_voice_profile(self, voice_id: str) -> bool:
        """Delete a saved voice profile."""
        import shutil

        if voice_id in self._voice_cache:
            del self._voice_cache[voice_id]
        if voice_id in self._voice_profiles:
            del self._voice_profiles[voice_id]

        voice_dir = self.voices_dir / voice_id
        if voice_dir.exists():
            shutil.rmtree(voice_dir)

        self._save_voice_manifest()
        logger.info(f"Voice profile deleted: {voice_id}")
        return True

    def list_voice_profiles(self) -> list[VoiceProfile]:
        """List all saved voice profiles."""
        return list(self._voice_profiles.values())

    def get_voice_profile(self, voice_id: str) -> Optional[VoiceProfile]:
        """Get a specific voice profile."""
        return self._voice_profiles.get(voice_id)

    # -------------------------------------------------------------------
    # ASR (Lazy Loading)
    # -------------------------------------------------------------------

    def load_asr(self, model_path: str = None) -> None:
        """Lazy-load Whisper ASR model."""
        if not self.is_loaded:
            raise RuntimeError("Model not loaded.")
        if self.model._asr_pipe is not None:
            logger.info("ASR already loaded")
            return

        if model_path is None:
            local_asr = self.models_dir / "whisper-large-v3-turbo"
            if local_asr.exists():
                model_path = str(local_asr)
            else:
                model_path = "openai/whisper-large-v3-turbo"

        logger.info(f"Loading ASR model from: {model_path}")
        self.model.load_asr_model(model_name=model_path)

    def transcribe(self, audio_path: str) -> str:
        """Transcribe audio file using Whisper ASR."""
        if not self.is_loaded:
            raise RuntimeError("Model not loaded.")
        if self.model._asr_pipe is None:
            self.load_asr()
        return self.model.transcribe(audio_path)

    # -------------------------------------------------------------------
    # System Status
    # -------------------------------------------------------------------

    def get_status(self) -> EngineStatus:
        """Get current engine status."""
        gpu_allocated = None
        gpu_total = None

        if self.device == "cuda" and torch.cuda.is_available():
            gpu_allocated = torch.cuda.memory_allocated() / (1024**2)
            gpu_total = torch.cuda.get_device_properties(0).total_mem / (1024**2)

        return EngineStatus(
            model_loaded=self.is_loaded,
            device=self.device,
            dtype=str(self.dtype),
            gpu_memory_allocated_mb=gpu_allocated,
            gpu_memory_total_mb=gpu_total,
            num_cached_voices=len(self._voice_cache),
            asr_loaded=self.model._asr_pipe is not None if self.model else False,
        )

    def get_supported_languages(self) -> list[dict]:
        """Get all supported languages."""
        from omnivoice.utils.lang_map import LANG_NAME_TO_ID, lang_display_name

        languages = [{"code": code, "name": lang_display_name(name)} for name, code in LANG_NAME_TO_ID.items()]
        languages.sort(key=lambda x: x["name"])
        return languages

    # -------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------

    def _load_voice_manifest(self):
        """Load voice profiles from disk."""
        manifest_path = self.voices_dir / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for item in data:
                profile = VoiceProfile(**item)
                self._voice_profiles[profile.id] = profile

    def _save_voice_manifest(self):
        """Save voice profiles manifest to disk."""
        manifest_path = self.voices_dir / "manifest.json"
        data = [asdict(p) for p in self._voice_profiles.values()]
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _reload_voice_cache(self):
        """Reload cached voice prompts from saved profiles."""
        from omnivoice.models.omnivoice import VoiceClonePrompt

        for voice_id, profile in self._voice_profiles.items():
            prompt_path = self.voices_dir / voice_id / "prompt.pt"
            if prompt_path.exists():
                try:
                    data = torch.load(str(prompt_path), map_location=self.device, weights_only=True)
                    prompt = VoiceClonePrompt(
                        ref_audio_tokens=data["ref_audio_tokens"].to(self.device),
                        ref_text=data["ref_text"],
                        ref_rms=data["ref_rms"],
                    )
                    self._voice_cache[voice_id] = prompt
                    logger.debug(f"Loaded voice cache: {profile.name} ({voice_id})")
                except Exception as e:
                    logger.warning(f"Failed to load voice cache {voice_id}: {e}")
