---
name: federated-evaluation-speed
description: Optimize inference and confusion-matrix evaluation for many federated client checkpoints. Benchmark independent model and row tile sizes, use GPU memory efficiently, choose a valid precision, run two or more GPUs, and resume exact evaluation shards. Use when model evaluation is slow, GPU memory limits the batch, or many models must score the same held-out split.
---

# Federated evaluation speed

Use the frozen checkpoint, dataset split and original prediction rule. Keep personalized full-test evaluation separate from evaluation on each client's own rows. Read the [VeReMi runbook](../../../docs/research/client-model-full-test.md) for this repository. For TPU runtime setup use [tpu-client-model-evaluation](../tpu-client-model-evaluation/SKILL.md).
For CPU tile and thread sweeps, use [federated-cpu-evaluation](../federated-cpu-evaluation/SKILL.md).

## Shape and memory

- Group independent model parameter and buffer rows with the same architecture and view. Run them together on a shared row tile. Tune two independent axes, model count G and row count B. Keep mixed backbones in separate groups. Treat TabM's ensemble axis and the client model axis independently.
- Keep weights mmap-backed and transfer one model tile at a time. Cache immutable test features, labels and rank mapping once per host. When VRAM allows, keep the whole FP16 cache on each GPU. Compare a resident FP32 copy if the repeated cast is material. Both storage choices feed the same FP32 feature values derived from the frozen FP16 cache.
- Read live free and total memory per device. Two T4 cards work on separate ID ranges with their own memory budgets. The combined capacity does not serve as the memory limit for one tile. Account for model weights, test cache, activations, integer confusion buffers and allocator workspace.

## Measure and choose

1. Collect a warm baseline on a trained checkpoint and real test rows. Record checkpoint verification, cache load, host-to-device transfer, inference and confusion reduction. Report product throughput in model–row pairs per wall second, peak bytes, precision and tile shape. Keep the measured GPU clear of competing work during the sweep.
2. From the repo root run `scripts/benchmark_gpu_tiles.py` inside this skill. Sweep joint G×B shapes from safe sizes. Use a smaller row panel and G for BERT or recurrent models. Test larger measured groups for light models. A candidate must preserve per-model CMs and paired predictions on the panel and retain VRAM headroom. Among shapes within measurement noise of the best rate, prefer the largest safe model group. Verify the winner on a complete production shard before making it the next run's default.
3. Begin with CUDA FP32. If FP16/BF16, TF32, a different operator or a compiled graph changes arithmetic, compare paired predictions, CMs and per-class/ten-metric deltas on the exact trained view. Keep the outcome beside the speed measurement. Use a precision validated for that backbone and rule.
4. Profile identifiable bottlenecks when the tile sweep stops improving speed. A **flat** sweep (same pairs/s across G×B) means the time sits inside kernels, not launches: read the CUDA profile for copy/concat and elementwise kernels around the GEMMs. Keep model–row tiles static, mask row padding, and accumulate integer CMs on device. Persist compact metrics and CMs.
5. Try FP32 `torch.compile` of the predict tile (`--compile`) once the sweep is flat. It fuses window concatenation and elementwise work while keeping FP32 math. Accept it only after a full-test shard of real models matches the eager CMs to a recorded flip rate, and note `compiled` in every shard receipt. Each shard process recompiles, so size shards to keep compile under ~10% of shard time.

## Run and resume

Use repository script `scripts/run_client_eval_gpu.py --devices 0 1` on a 2-GPU host. Set group size, row batch and shard size from measurements. Each GPU works on disjoint model-ID shards. For CUDA OOM retry the uncommitted shard with fewer models or rows. Reuse completed shards after checking checkpoint identity, cache hash, ID coverage and label supports. Use per-session time budgets and resume missing ID ranges. For Kaggle, pin the working 2×T4 image and verify both devices inside the private notebook.

A continuation session carries only the **missing shard list** (`--only-shards START ...`); the collector joins the new shards with the committed ones of the same exact ref. Embedding committed CMs in the notebook inflates it past Kaggle's save limit (400 Bad Request at ~3 MB).

Before a wave, estimate quota as `models × measured GPU-s/model ÷ devices + setup` per run and compare with live quota. When a backbone's estimate exceeds the budget, report the number and the options to the owner before launching it.
