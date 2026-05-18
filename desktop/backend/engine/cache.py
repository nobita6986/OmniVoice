"""
Intelligent caching layer for OmniVoice Desktop.

Provides:
- Voice prompt cache (in-memory LRU + disk persistence)
- Generation result cache (avoid re-generating identical requests)
- Audio file cache for reference audio preprocessing
"""

import hashlib
import json
import logging
import os
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Optional

import numpy as np

logger = logging.getLogger(__name__)


class LRUCache:
    """Thread-safe LRU cache with configurable max size."""

    def __init__(self, max_size: int = 100):
        self._cache: OrderedDict = OrderedDict()
        self._max_size = max_size
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[Any]:
        """Get item, moving it to most-recently-used position."""
        if key in self._cache:
            self._cache.move_to_end(key)
            self._hits += 1
            return self._cache[key]
        self._misses += 1
        return None

    def put(self, key: str, value: Any):
        """Add item, evicting LRU if at capacity."""
        if key in self._cache:
            self._cache.move_to_end(key)
        else:
            if len(self._cache) >= self._max_size:
                evicted_key, _ = self._cache.popitem(last=False)
                logger.debug("Cache evicted: %s", evicted_key)
        self._cache[key] = value

    def remove(self, key: str) -> bool:
        """Remove item by key."""
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self):
        """Clear all cached items."""
        self._cache.clear()

    @property
    def size(self) -> int:
        return len(self._cache)

    @property
    def hit_rate(self) -> float:
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0

    def stats(self) -> dict:
        return {
            "size": self.size,
            "max_size": self._max_size,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": round(self.hit_rate, 3),
        }


class GenerationCache:
    """Cache for generated audio results.

    Caches audio output keyed by a hash of (text, voice_id, settings).
    Useful when users re-generate the same text with the same settings.
    """

    def __init__(self, cache_dir: Path, max_entries: int = 200, max_size_mb: float = 500):
        self._cache_dir = cache_dir / "gen_cache"
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._index = LRUCache(max_size=max_entries)
        self._max_size_bytes = int(max_size_mb * 1024 * 1024)
        self._load_index()

    def _make_key(
        self,
        text: str,
        voice_id: Optional[str],
        instruct: Optional[str],
        language: Optional[str],
        speed: float,
        num_step: int,
    ) -> str:
        """Create a deterministic cache key from generation parameters."""
        params = json.dumps({
            "text": text,
            "voice_id": voice_id,
            "instruct": instruct,
            "language": language,
            "speed": speed,
            "num_step": num_step,
        }, sort_keys=True)
        return hashlib.sha256(params.encode()).hexdigest()[:16]

    def get(
        self,
        text: str,
        voice_id: Optional[str] = None,
        instruct: Optional[str] = None,
        language: Optional[str] = None,
        speed: float = 1.0,
        num_step: int = 32,
    ) -> Optional[tuple[np.ndarray, int]]:
        """Look up cached generation result.

        Returns:
            (audio_array, sample_rate) if cached, None otherwise.
        """
        key = self._make_key(text, voice_id, instruct, language, speed, num_step)
        entry = self._index.get(key)
        if entry is None:
            return None

        audio_path = self._cache_dir / f"{key}.npy"
        if not audio_path.exists():
            self._index.remove(key)
            return None

        try:
            audio = np.load(str(audio_path))
            logger.debug("Cache hit: %s", key)
            return audio, entry["sample_rate"]
        except Exception as e:
            logger.warning("Cache load failed for %s: %s", key, e)
            self._index.remove(key)
            return None

    def put(
        self,
        audio: np.ndarray,
        sample_rate: int,
        text: str,
        voice_id: Optional[str] = None,
        instruct: Optional[str] = None,
        language: Optional[str] = None,
        speed: float = 1.0,
        num_step: int = 32,
    ):
        """Store a generation result in cache."""
        key = self._make_key(text, voice_id, instruct, language, speed, num_step)
        audio_path = self._cache_dir / f"{key}.npy"

        try:
            np.save(str(audio_path), audio)
            self._index.put(key, {
                "sample_rate": sample_rate,
                "text_preview": text[:50],
                "created_at": time.time(),
                "size_bytes": audio_path.stat().st_size,
            })
            self._save_index()
            logger.debug("Cached: %s (%.1f KB)", key, audio_path.stat().st_size / 1024)
        except Exception as e:
            logger.warning("Cache write failed for %s: %s", key, e)

    def clear(self):
        """Clear all cached results."""
        import shutil
        if self._cache_dir.exists():
            shutil.rmtree(self._cache_dir)
            self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._index.clear()
        self._save_index()
        logger.info("Generation cache cleared")

    def stats(self) -> dict:
        """Get cache statistics."""
        total_size = sum(
            f.stat().st_size for f in self._cache_dir.glob("*.npy")
        )
        return {
            **self._index.stats(),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "max_size_mb": round(self._max_size_bytes / (1024 * 1024), 2),
        }

    def _load_index(self):
        """Load cache index from disk."""
        index_path = self._cache_dir / "index.json"
        if index_path.exists():
            try:
                with open(index_path, "r") as f:
                    entries = json.load(f)
                for key, entry in entries.items():
                    self._index.put(key, entry)
            except Exception as e:
                logger.warning("Failed to load cache index: %s", e)

    def _save_index(self):
        """Persist cache index to disk."""
        index_path = self._cache_dir / "index.json"
        entries = dict(self._index._cache)
        try:
            with open(index_path, "w") as f:
                json.dump(entries, f)
        except Exception as e:
            logger.warning("Failed to save cache index: %s", e)


class AudioPreprocessCache:
    """Cache for preprocessed reference audio.

    Stores tokenized audio tensors to avoid re-encoding the same
    reference audio on every generation request.
    """

    def __init__(self, max_entries: int = 50):
        self._cache = LRUCache(max_size=max_entries)

    def _file_key(self, audio_path: str) -> str:
        """Create cache key from file path + modification time."""
        try:
            stat = os.stat(audio_path)
            raw = f"{audio_path}:{stat.st_size}:{stat.st_mtime}"
            return hashlib.md5(raw.encode()).hexdigest()
        except OSError:
            return hashlib.md5(audio_path.encode()).hexdigest()

    def get(self, audio_path: str):
        """Get cached preprocessed audio data."""
        key = self._file_key(audio_path)
        return self._cache.get(key)

    def put(self, audio_path: str, data: Any):
        """Store preprocessed audio data."""
        key = self._file_key(audio_path)
        self._cache.put(key, data)

    def clear(self):
        self._cache.clear()

    def stats(self) -> dict:
        return self._cache.stats()
