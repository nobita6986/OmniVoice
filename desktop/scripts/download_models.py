"""
OmniVoice Desktop - Model Download Script.

Downloads required models for offline use. Run this once during
initial setup or when updating models.

Usage:
    python -m desktop.scripts.download_models
    python -m desktop.scripts.download_models --models omnivoice whisper
    python -m desktop.scripts.download_models --output-dir /path/to/models
"""

import argparse
import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════
# Model Registry
# ═══════════════════════════════════════════════════════

MODELS = {
    "omnivoice": {
        "repo_id": "k2-fsa/OmniVoice",
        "description": "OmniVoice TTS model (600+ languages)",
        "estimated_size_gb": 2.5,
        "required": True,
        "local_name": "omnivoice",
    },
    "audio_tokenizer": {
        "repo_id": "eustlb/higgs-audio-v2-tokenizer",
        "description": "Higgs Audio V2 Tokenizer (audio codec)",
        "estimated_size_gb": 0.5,
        "required": True,
        "local_name": "audio_tokenizer",
        "note": "Usually bundled with OmniVoice model. Download separately if missing.",
    },
    "whisper": {
        "repo_id": "openai/whisper-large-v3-turbo",
        "description": "Whisper ASR (for auto-transcribing reference audio)",
        "estimated_size_gb": 3.0,
        "required": False,
        "local_name": "whisper-large-v3-turbo",
    },
}


def get_default_models_dir() -> Path:
    """Get the default models directory."""
    return Path(os.path.expanduser("~/.omnivoice/models"))


def check_model_exists(models_dir: Path, model_key: str) -> bool:
    """Check if a model is already downloaded."""
    info = MODELS[model_key]
    model_path = models_dir / info["local_name"]
    return model_path.exists() and any(model_path.iterdir())


def download_model(
    model_key: str,
    models_dir: Path,
    force: bool = False,
) -> bool:
    """Download a single model from HuggingFace Hub.

    Args:
        model_key: Key in MODELS dict.
        models_dir: Target directory.
        force: Re-download even if exists.

    Returns:
        True if download was successful.
    """
    from huggingface_hub import snapshot_download

    info = MODELS[model_key]
    local_path = models_dir / info["local_name"]

    if not force and check_model_exists(models_dir, model_key):
        logger.info(f"[{model_key}] Already downloaded at: {local_path}")
        return True

    logger.info(f"[{model_key}] Downloading: {info['repo_id']}")
    logger.info(f"  Description: {info['description']}")
    logger.info(f"  Estimated size: ~{info['estimated_size_gb']:.1f} GB")
    logger.info(f"  Target: {local_path}")

    try:
        snapshot_download(
            repo_id=info["repo_id"],
            local_dir=str(local_path),
            local_dir_use_symlinks=False,
        )
        logger.info(f"[{model_key}] Download complete!")
        return True
    except Exception as e:
        logger.error(f"[{model_key}] Download failed: {e}")
        return False


def list_models(models_dir: Path):
    """List available models and their download status."""
    print("\n" + "=" * 60)
    print("  OmniVoice Desktop - Model Status")
    print("=" * 60)
    print(f"\n  Models directory: {models_dir}\n")

    total_required_gb = 0
    total_optional_gb = 0

    for key, info in MODELS.items():
        exists = check_model_exists(models_dir, key)
        status = "DOWNLOADED" if exists else "NOT DOWNLOADED"
        required = "REQUIRED" if info["required"] else "OPTIONAL"
        icon = "  [OK]" if exists else "  [  ]"

        print(f"{icon} {key}")
        print(f"       {info['description']}")
        print(f"       Status: {status} | {required} | ~{info['estimated_size_gb']:.1f} GB")
        print()

        if info["required"]:
            total_required_gb += info["estimated_size_gb"]
        else:
            total_optional_gb += info["estimated_size_gb"]

    print("-" * 60)
    print(f"  Required disk space: ~{total_required_gb:.1f} GB")
    print(f"  Optional (ASR):      ~{total_optional_gb:.1f} GB")
    print(f"  Total:               ~{total_required_gb + total_optional_gb:.1f} GB")
    print("=" * 60 + "\n")


def download_all(
    models_dir: Path,
    model_keys: list[str] = None,
    include_optional: bool = False,
    force: bool = False,
):
    """Download all specified models.

    Args:
        models_dir: Target directory.
        model_keys: Specific models to download (None = all required).
        include_optional: Include optional models.
        force: Re-download even if exists.
    """
    models_dir.mkdir(parents=True, exist_ok=True)

    if model_keys:
        keys_to_download = model_keys
    else:
        keys_to_download = [
            k for k, v in MODELS.items() if v["required"] or include_optional
        ]

    print(f"\nDownloading {len(keys_to_download)} model(s) to: {models_dir}\n")

    results = {}
    for key in keys_to_download:
        if key not in MODELS:
            logger.warning(f"Unknown model: {key}")
            results[key] = False
            continue
        results[key] = download_model(key, models_dir, force=force)

    # Summary
    print("\n" + "=" * 40)
    print("  Download Summary")
    print("=" * 40)
    for key, success in results.items():
        icon = "OK" if success else "FAILED"
        print(f"  [{icon}] {key}")
    print()

    failed = [k for k, v in results.items() if not v]
    if failed:
        logger.error(f"Failed downloads: {', '.join(failed)}")
        return False
    return True


def main():
    parser = argparse.ArgumentParser(
        prog="download_models",
        description="Download OmniVoice models for offline use.",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        choices=list(MODELS.keys()),
        help="Specific models to download (default: all required)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory (default: ~/.omnivoice/models)",
    )
    parser.add_argument(
        "--include-optional",
        action="store_true",
        default=False,
        help="Include optional models (Whisper ASR)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Force re-download even if exists",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        default=False,
        help="List models and their status",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    models_dir = Path(args.output_dir) if args.output_dir else get_default_models_dir()

    if args.list:
        list_models(models_dir)
        return 0

    success = download_all(
        models_dir=models_dir,
        model_keys=args.models,
        include_optional=args.include_optional,
        force=args.force,
    )

    if success:
        print("All models downloaded successfully!")
        print(f"Models are stored at: {models_dir}")
        print("\nYou can now run the desktop app fully offline.")
        return 0
    else:
        print("Some models failed to download. Please check your connection and try again.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
