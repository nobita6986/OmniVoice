"""
OmniVoice Desktop - FastAPI Backend Server.

Main entry point for the local API server that wraps the OmniVoice engine.
Runs on localhost and serves the desktop frontend.

Usage:
    python -m desktop.backend.server --model k2-fsa/OmniVoice --port 9721
    python -m desktop.backend.server --model ~/.omnivoice/models/omnivoice
"""

import argparse
import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .engine import OmniVoiceEngine

# Global engine instance
engine = OmniVoiceEngine()

logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(
        prog="omnivoice-desktop-server",
        description="OmniVoice Desktop API Server",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model path or HuggingFace repo ID (default: auto-detect local or k2-fsa/OmniVoice)",
    )
    parser.add_argument(
        "--device",
        default=None,
        help="Compute device: cuda, mps, cpu (default: auto-detect)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Server host (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=9721,
        help="Server port (default: 9721)",
    )
    parser.add_argument(
        "--load-asr",
        action="store_true",
        default=False,
        help="Load Whisper ASR model at startup",
    )
    parser.add_argument(
        "--asr-model",
        default=None,
        help="ASR model path or repo ID",
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Data directory (default: ~/.omnivoice)",
    )
    parser.add_argument(
        "--no-auto-load",
        action="store_true",
        default=False,
        help="Don't auto-load model at startup (load via API instead)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level (default: INFO)",
    )
    return parser.parse_args()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - load model on startup, cleanup on shutdown."""
    args = app.state.args

    if not args.no_auto_load:
        logger.info("Auto-loading model at startup...")
        try:
            engine.load_model(
                model_path=args.model,
                device=args.device,
                load_asr=args.load_asr,
                asr_model_path=args.asr_model,
            )
            logger.info("Model loaded successfully!")

            # Warm-up inference to pre-compile kernels
            from .engine.warmup import warmup_model
            warmup_model(engine)

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            logger.info("Server will start without model. Use /api/v1/system/load-model to load later.")

    yield

    # Cleanup
    logger.info("Shutting down, unloading model...")
    engine.unload_model()


def create_app(args=None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="OmniVoice Desktop API",
        description="Local API server for OmniVoice text-to-speech engine",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Store args for lifespan access
    if args is None:
        args = argparse.Namespace(
            model=None, device=None, load_asr=False,
            asr_model=None, no_auto_load=True,
        )
    app.state.args = args

    # CORS - allow frontend to connect
    app.middleware("http")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Desktop app - localhost only
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routes
    from .api.routes.synthesis import router as synthesis_router
    from .api.routes.system import router as system_router
    from .api.routes.voices import router as voices_router
    from .api.routes.websocket import router as websocket_router

    app.include_router(synthesis_router)
    app.include_router(voices_router)
    app.include_router(system_router)
    app.include_router(websocket_router)

    @app.get("/")
    async def root():
        return {
            "name": "OmniVoice Desktop API",
            "version": "0.1.0",
            "status": "running",
            "model_loaded": engine.is_loaded,
        }

    return app


def main():
    args = parse_args()

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(name)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    # Initialize engine with data dir
    global engine
    engine = OmniVoiceEngine(data_dir=args.data_dir)

    # Create app
    app = create_app(args)

    # Run server
    logger.info(f"Starting OmniVoice Desktop API on http://{args.host}:{args.port}")
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=args.log_level.lower(),
        access_log=False,
    )


if __name__ == "__main__":
    main()
