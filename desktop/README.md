# OmniVoice Desktop

**Offline Text-to-Speech Application for 600+ Languages**

A full-featured desktop application wrapping [OmniVoice](https://github.com/k2-fsa/OmniVoice) for offline TTS with voice cloning, voice design, and batch processing.

## Features

- **Voice Clone** — Clone any voice from 3-10s reference audio
- **Voice Design** — Create custom voices by describing attributes (gender, age, pitch, accent)
- **600+ Languages** — Supports the most languages of any TTS system
- **Fully Offline** — No internet needed after initial model download
- **Voice Library** — Save and reuse voice profiles instantly
- **Batch Processing** — Generate multiple audio files at once
- **Cross-Platform** — Windows, macOS (Intel + Apple Silicon), Linux
- **GPU Accelerated** — NVIDIA CUDA, Apple MPS, or CPU fallback

## Architecture

```
┌─────────────────────────────────────────────────┐
│         Tauri Desktop Shell (Rust)               │
│         - Window management                      │
│         - System tray                           │
│         - Python process lifecycle              │
├─────────────────────────────────────────────────┤
│         React Frontend (TypeScript)              │
│         - Voice Clone / Design / Library UI     │
│         - Audio player / recorder               │
│         - Real-time generation progress         │
├─────────────────────────────────────────────────┤
│         FastAPI Backend (Python)                  │
│         - REST API + WebSocket                  │
│         - OmniVoice engine wrapper              │
│         - Caching & warm-up optimization        │
├─────────────────────────────────────────────────┤
│         OmniVoice Model (PyTorch)                │
│         - Diffusion language model              │
│         - Audio tokenizer (Higgs V2)            │
│         - Optional Whisper ASR                  │
└─────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
# Python backend
pip install -e ../  # Install OmniVoice package
pip install -e .    # Install desktop dependencies

# Frontend
cd frontend && npm install
```

### 2. Download Models (First Time Only)

```bash
python -m scripts.download_models

# Or with Whisper ASR:
python -m scripts.download_models --include-optional
```

### 3. Run

**Development mode (separate processes):**

```bash
# Terminal 1: Backend
python -m backend.server --model k2-fsa/OmniVoice

# Terminal 2: Frontend
cd frontend && npm run dev
```

**Production mode (Tauri):**

```bash
cd frontend && npx tauri dev
```

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Windows 10+ / macOS 12+ / Ubuntu 22+ | Windows 11 / macOS 14 |
| RAM | 8 GB | 16 GB |
| GPU | Not required | NVIDIA 6GB+ VRAM |
| Disk | 5 GB | 10 GB |
| Python | 3.10+ | 3.12 |
| Node.js | 18+ | 22 |

## Project Structure

```
desktop/
├── backend/                 # Python FastAPI server
│   ├── api/routes/         # REST API endpoints
│   ├── engine/             # OmniVoice wrapper + optimization
│   │   ├── omnivoice_engine.py  # Core engine
│   │   ├── warmup.py      # Model warm-up
│   │   ├── cache.py       # LRU caching
│   │   └── streaming.py   # WebSocket progress
│   ├── utils/             # Config management
│   └── server.py          # FastAPI app entry point
├── frontend/               # Tauri + React UI
│   ├── src/               # React TypeScript source
│   │   ├── pages/         # Voice Clone/Design/Library/etc.
│   │   ├── components/    # Reusable UI components
│   │   ├── hooks/         # Custom React hooks
│   │   ├── store/         # Zustand state management
│   │   └── lib/           # API client
│   └── src-tauri/         # Rust Tauri backend
├── scripts/               # Build & setup scripts
│   ├── download_models.py # Model downloader
│   ├── first_run_setup.py # Setup wizard
│   └── build/             # Platform build scripts
├── config/                # Default configuration
└── README.md
```

## API Reference

The backend serves a REST API on `http://127.0.0.1:9721`:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/synthesize` | POST | Basic TTS (auto voice) |
| `/api/v1/clone` | POST | Voice cloning |
| `/api/v1/design` | POST | Voice design |
| `/api/v1/batch` | POST | Batch synthesis |
| `/api/v1/voices` | GET/POST/DELETE | Voice library CRUD |
| `/api/v1/system/status` | GET | Engine status |
| `/api/v1/system/languages` | GET | 600+ languages list |
| `/api/v1/system/load-model` | POST | Load/switch model |
| `/ws/stream` | WebSocket | Real-time generation progress |

## Building for Distribution

```bash
# Linux (.deb / .AppImage)
./scripts/build/build_linux.sh

# macOS (.dmg)
./scripts/build/build_macos.sh

# Windows (.msi / .exe)
.\scripts\build\build_windows.ps1
```

## Configuration

User config is stored at `~/.omnivoice/config.toml`. Key settings:

```toml
[engine]
device = "auto"          # auto | cuda | mps | cpu
dtype = "float16"        # float16 | float32

[generation]
default_num_step = 32    # 4 (fast) to 64 (best quality)
default_speed = 1.0      # Speaking speed

[asr]
auto_load = false        # Load Whisper at startup
```

## License

Apache 2.0 — Same as OmniVoice.
