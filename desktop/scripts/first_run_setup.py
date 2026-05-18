"""
OmniVoice Desktop - First Run Setup Wizard.

Interactive CLI wizard that runs on first launch to:
1. Check system requirements
2. Download required models
3. Configure settings
4. Verify installation

Usage:
    python -m desktop.scripts.first_run_setup
"""

import logging
import os
import platform
import shutil
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

DATA_DIR = Path(os.path.expanduser("~/.omnivoice"))
SETUP_MARKER = DATA_DIR / ".setup_complete"


def is_first_run() -> bool:
    """Check if this is the first time running."""
    return not SETUP_MARKER.exists()


def mark_setup_complete():
    """Mark that setup has been completed."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SETUP_MARKER.touch()


def check_system_requirements() -> dict:
    """Check system meets minimum requirements."""
    import psutil if hasattr(sys.modules.get("psutil", None), "__version__") else None

    results = {
        "os": platform.system(),
        "arch": platform.machine(),
        "python": platform.python_version(),
        "python_ok": sys.version_info >= (3, 10),
    }

    # Check RAM
    try:
        import psutil
        ram_gb = psutil.virtual_memory().total / (1024**3)
        results["ram_gb"] = round(ram_gb, 1)
        results["ram_ok"] = ram_gb >= 8
    except ImportError:
        results["ram_gb"] = "unknown"
        results["ram_ok"] = True  # Assume OK if can't check

    # Check disk space
    disk_usage = shutil.disk_usage(str(DATA_DIR.parent))
    free_gb = disk_usage.free / (1024**3)
    results["disk_free_gb"] = round(free_gb, 1)
    results["disk_ok"] = free_gb >= 10

    # Check GPU
    results["gpu"] = "none"
    results["gpu_ok"] = True  # CPU fallback always works

    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_mem / (1024**3)
            results["gpu"] = f"{gpu_name} ({vram:.1f} GB)"
            results["gpu_vram_gb"] = round(vram, 1)
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            results["gpu"] = "Apple Silicon (MPS)"
    except ImportError:
        results["gpu"] = "torch not installed"

    return results


def print_banner():
    """Print welcome banner."""
    print()
    print("  ╔═══════════════════════════════════════════╗")
    print("  ║                                           ║")
    print("  ║     OmniVoice Desktop - Setup Wizard      ║")
    print("  ║                                           ║")
    print("  ║  Offline Text-to-Speech for 600+ langs    ║")
    print("  ║                                           ║")
    print("  ╚═══════════════════════════════════════════╝")
    print()


def print_requirements(results: dict):
    """Print system requirements check results."""
    def status(ok): return "  [OK]" if ok else "  [!!]"

    print("  System Requirements Check:")
    print("  " + "─" * 40)
    print(f"{status(results['python_ok'])} Python: {results['python']}")
    print(f"{status(results.get('ram_ok', True))} RAM: {results.get('ram_gb', '?')} GB (min: 8 GB)")
    print(f"{status(results.get('disk_ok', True))} Free Disk: {results.get('disk_free_gb', '?')} GB (need: ~10 GB)")
    print(f"  [..] GPU: {results.get('gpu', 'unknown')}")
    print(f"  [..] OS: {results['os']} ({results['arch']})")
    print()

    all_ok = results.get("python_ok", False) and results.get("ram_ok", True) and results.get("disk_ok", True)
    if all_ok:
        print("  All requirements met!")
    else:
        print("  WARNING: Some requirements not met. App may run slowly.")
    print()
    return all_ok


def run_model_download(include_whisper: bool = False):
    """Download required models."""
    from .download_models import download_all, get_default_models_dir

    models_dir = get_default_models_dir()
    model_keys = ["omnivoice"]
    if include_whisper:
        model_keys.append("whisper")

    return download_all(
        models_dir=models_dir,
        model_keys=model_keys,
        force=False,
    )


def create_default_config():
    """Create user config from defaults."""
    from desktop.backend.utils.config import ensure_user_config
    config_path = ensure_user_config()
    print(f"  Config created: {config_path}")


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    print_banner()

    if not is_first_run():
        print("  Setup has already been completed.")
        print("  To re-run setup, delete: ~/.omnivoice/.setup_complete")
        print()
        response = input("  Re-run setup anyway? [y/N]: ").strip().lower()
        if response != "y":
            return 0

    # Step 1: Check requirements
    print("  Step 1/4: Checking system requirements...")
    print()
    results = check_system_requirements()
    print_requirements(results)

    if not results.get("disk_ok", True):
        print("  ERROR: Not enough disk space. Need at least 10 GB free.")
        print("  Free up space and try again.")
        return 1

    # Step 2: Download models
    print("  Step 2/4: Downloading models...")
    print()
    print("  This will download ~3 GB of model files.")
    print("  Models will be stored at: ~/.omnivoice/models/")
    print()

    # Ask about Whisper
    include_whisper = False
    response = input("  Include Whisper ASR (~3 GB extra, for auto-transcription)? [y/N]: ").strip().lower()
    if response == "y":
        include_whisper = True

    print()
    success = run_model_download(include_whisper=include_whisper)
    if not success:
        print()
        print("  Model download failed. Check your internet connection.")
        print("  You can retry later with: python -m desktop.scripts.download_models")
        return 1

    # Step 3: Create config
    print()
    print("  Step 3/4: Creating configuration...")
    create_default_config()
    print()

    # Step 4: Verify
    print("  Step 4/4: Verifying installation...")
    print()

    from .download_models import check_model_exists, get_default_models_dir
    models_dir = get_default_models_dir()
    if check_model_exists(models_dir, "omnivoice"):
        print("  [OK] OmniVoice model ready")
    else:
        print("  [!!] OmniVoice model not found")

    if include_whisper and check_model_exists(models_dir, "whisper"):
        print("  [OK] Whisper ASR model ready")

    # Mark complete
    mark_setup_complete()

    print()
    print("  ═══════════════════════════════════════════")
    print("  Setup Complete!")
    print("  ═══════════════════════════════════════════")
    print()
    print("  You can now run OmniVoice Desktop:")
    print("    python -m desktop.backend.server")
    print()
    print("  Or launch the desktop app directly.")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
