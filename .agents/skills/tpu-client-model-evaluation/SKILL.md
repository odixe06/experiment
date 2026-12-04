---
name: tpu-client-model-evaluation
description: Compare TPU and GPU inference for many personalized federated checkpoints on a common test split, benchmark row and model batch sizes, then evaluate and join exact per-model confusion matrices. Use for TPU pilot, per-client full-test evaluation, precision parity or throughput planning.
---

# TPU evaluation of personalized models

Use the official checkpoint, frozen dataset and original decision rule per run. A client model sees the same complete test split as every other client model. Keep results in a separate evaluation report. Distinguish model-head and prototype views. Read the project [TPU feasibility notes](../../../docs/research/tpu-evaluation-feasibility.md) for verified runtime sources and the [runbook](../../../docs/research/client-model-full-test.md) for VeReMi 5k.

## Pilot

1. Verify actual TPU allocation and compatible runtime. Prefer TorchTPU with `torch.device("tpu")`, `torch.compile(..., backend="tpu")` and FP32 matmul precision `highest`. Use existing PyTorch/XLA with `PJRT_DEVICE=TPU` if the provider image requires it. A CPU tensor or failed device smoke blocks any TPU claim.
2. Make a sample with `scripts/sample_test.py` from the repository root. Use identical checkpoint tensors, input bytes and labels across CPU, GPU FP32, GPU FP16 and TPU FP32. The synthetic-weight probe tests runtime/operator support, then repeat with audited trained weights and the actual view, including masked prototypes where relevant. Use `scripts/probe.py` for measurements and `scripts/compare_probe.py` for fingerprint-checked paired comparisons.
3. Sweep both dimensions. Start with 2 models × 128 rows for correctness. Try 4 × 1,024 and 8 × 4,096 for light backbones. For BERT and BiGRU, increase from a smaller B and G while measuring peak memory and compile time. Keep tile shapes fixed, synchronize timed execution, and separately measure cold compile and end-to-end throughput. Prefer models × rows per second. On an OOM change G/B and keep checkpoint weights and test rows fixed. A single-device microbenchmark gives no multi-chip ETA.
4. Check argmax, CM, label support, all ten metrics and per-class F1. Report ties, rare classes and divergent backbones. Compare alternate precision only with a paired result. Record metric deltas before selecting a deployment configuration. Verify the production confusion path and tail masking on TPU before scaling.

## Runtime facts (Kaggle v5e-8, 04/12/2026)

- Prove the hardware first with `scripts/build_tpu_device_probe.py` (no data, minutes): PJRT device type and count, `/dev/accel*`, FP32 matmul error at default vs `highest`, and one pinned process per chip. The Kaggle TPU image ships `torch_xla` (2.8) with `libtpu`, so the repository's `--backend xla` path applies.
- XLA multiplies f32 in one BF16 pass by default: the 03/12 pilot (`cedar-azimuth/1`) ran on TPU yet flipped argmax on most grid cells. `eval_client_models.runtime("xla")` now forces `highest`; repeat parity with that before quoting any TPU throughput.
- Per-chip workers: `scripts/run_client_eval_gpu.py --backend xla --devices 0 … 7` launches one process per chip with `TPU_VISIBLE_CHIPS=i`, process/chip bounds `1,1,1` and a distinct `TPU_PROCESS_PORT`. A parent that imports `torch_xla` holds the chips, so keep the parent TPU-free.
- Kaggle TPU sessions often sit in QUEUED for hours. Treat TPU as a parallel pilot; GPU stays the production path until a full-test TPU shard matches GPU FP32 CMs.

## Full evaluation

- Enumerate audited round-50 views with the project inventory. Restore exact training-rank shards and verify checkpoint hashes and client IDs. For legacy single-model banks, reconstruct rank order with training row counts and stable sorting. Mixed banks carry IDs and assignment metadata. A per-round small model snapshot may omit personal banks.
- Prepare the locked test split and training counts once with `scripts/cache_client_eval.py`. Verify the manifest and array hashes before reusing or staging the mmap cache. Measure cache build time, cold read and reused load separately. Share one disk copy per host.
- Keep model blocks independent per device. Each block must process every test row once. Use static padding with integer confusion accumulation and check each model's class histogram against the test labels. Transfer only the necessary model bank and test tiles. An optional resident FP16 test copy saves host-to-device traffic when HBM permits. Reuse the grouped forward and the original head, ensemble or prototype rule.
- Persist one receipt and CM file per model-ID range. Join runs with identical fingerprints, require model IDs exactly once and report both pooled metrics and mean metrics across models. Resume from missing ID ranges. See the [project commands](../../../docs/research/client-model-full-test.md).

## Kaggle

Use `scripts/build_kaggle_probe.py` from the repository root. Generate a private notebook and keep CPU/GPU image metadata absent for TPU. Use the repo's `kaggle-training-notebook` and shared `kaggle-push` workflow. Check TPU quota and active TPU batch slots before launching. For the pilot, collect the exact notebook version and both the result artifacts and runtime log. Use the owner-approved compute provider.
