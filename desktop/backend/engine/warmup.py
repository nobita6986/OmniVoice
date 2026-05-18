"""
Model warm-up utilities.

Performs a lightweight inference pass after model loading to
pre-compile CUDA kernels, allocate memory pools, and eliminate
cold-start latency on the first real request.
"""

import logging
import time

import numpy as np
import torch

logger = logging.getLogger(__name__)


def warmup_model(engine, num_warmup_runs: int = 1) -> float:
    """Run warm-up inference to pre-compile GPU kernels.

    Args:
        engine: OmniVoiceEngine instance with model loaded.
        num_warmup_runs: Number of warm-up passes.

    Returns:
        Total warm-up time in seconds.
    """
    if not engine.is_loaded:
        logger.warning("Cannot warm up: model not loaded")
        return 0.0

    logger.info("Starting model warm-up (%d run(s))...", num_warmup_runs)
    start_time = time.time()

    # Short text to minimize compute while still triggering all code paths
    warmup_text = "Hello."

    try:
        for i in range(num_warmup_runs):
            # Use minimal steps for speed
            from omnivoice import OmniVoiceGenerationConfig

            gen_config = OmniVoiceGenerationConfig(
                num_step=4,  # Minimum steps
                guidance_scale=0.0,  # No CFG = faster
                denoise=False,
                postprocess_output=False,
            )

            _ = engine.model.generate(
                text=warmup_text,
                generation_config=gen_config,
            )

            if i == 0:
                logger.debug("Warm-up run %d complete", i + 1)

        # Clear GPU cache after warmup
        if engine.device == "cuda":
            torch.cuda.empty_cache()

    except Exception as e:
        logger.warning("Warm-up failed (non-fatal): %s", e)

    elapsed = time.time() - start_time
    logger.info("Model warm-up complete in %.2fs", elapsed)
    return elapsed


def warmup_torch_compile(engine) -> bool:
    """Attempt to torch.compile the model for faster inference.

    Only works with PyTorch 2.0+ and CUDA. Falls back gracefully
    if compilation is not supported.

    Args:
        engine: OmniVoiceEngine instance.

    Returns:
        True if compilation succeeded.
    """
    if not engine.is_loaded:
        return False

    if engine.device != "cuda":
        logger.info("torch.compile skipped (only supported on CUDA)")
        return False

    try:
        torch_version = tuple(int(x) for x in torch.__version__.split(".")[:2])
        if torch_version < (2, 0):
            logger.info("torch.compile requires PyTorch 2.0+, got %s", torch.__version__)
            return False

        logger.info("Applying torch.compile to model (this may take 30-60s)...")
        start = time.time()

        # Compile only the LLM backbone (most compute-heavy)
        engine.model.llm = torch.compile(
            engine.model.llm,
            mode="reduce-overhead",  # Best for inference
            fullgraph=False,
        )

        elapsed = time.time() - start
        logger.info("torch.compile applied in %.1fs", elapsed)
        return True

    except Exception as e:
        logger.warning("torch.compile failed (non-fatal): %s", e)
        return False
