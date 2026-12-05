---
name: federated-cpu-evaluation
description: Diagnose and optimize CPU full-test evaluation for federated client checkpoints on VeReMi 5k. Use for Kaggle CPU probes, CPU tile and thread sweeps, CPU/GPU parity, and planning resumable evaluation across 5,343 client models without GPU quota.
---

# Federated CPU evaluation

## Freeze inputs and verify the notebook

- Use the audited R50 ref, view, state hashes and the same 9,347,679 test rows as the GPU shard. Read the [eval runbook](../../../docs/research/client-model-full-test.md) for scoring and coverage.
- Build the private CPU notebook with [build_client_eval_cpu_probe.py](../../../scripts/build_client_eval_cpu_probe.py). It restores the same checkpoint and cache as the DT GPU builder. Use `--first-id` and `--models` for the client range. Run from repo root.
- When adapting a generated notebook, execute every startup cell with CUDA hidden and execute the substituted eval block with a fixture through its subprocess call. `compile()` allowed an unbound `SCENARIO` and a nested `torch.cuda.get_device_capability` check to ship on 05/12. Render the scenario into the CPU invocation and check CPU metadata and the emitted argv. Before opening a batch wave, submit one missing ID per notebook layout and audit its exact-ref CM on Kaggle.
- Before further pushes, inspect worker logs on exact refs. Kaggle can return `ERROR` and zero files while retaining a kernel log. Require the full `clients-*.json` / `.npz` pair and sweep receipt before marking a probe collected. Route authorized pushes through the guarded Kaggle workflow.
- Use the official row's checkpoint ref and view before assigning any client IDs. TabM FedTGP uses `client_proto` in this project. Validate the rendered notebook view and the collected CM receipt against the requested view. Preserve artifacts from other views without counting them toward a `client` wave.
- Size Kaggle waves by live batch CPU slots from the kaggle-push kernel registry (`slots`). Use up to five concurrent CPU sessions per eligible account and check GPU slots independently. The shared guard spaces consecutive CPU pushes on different accounts by 10 seconds. The same-account wait remains 10 minutes. Give each confirmed shard a distinct slug and exact receipt.
- If scoped inventory or status fails on the default Kaggle API route, retry the read with the bounded account-scoped API route used by the project. Check a known exact ref on the same account. A 401/404 on one route leaves slot and acceptance unknown. Reconcile the exact slug before retrying a push.

## Measure on the target CPU

1. Establish eager FP32 baseline. Sweep model group, row batch and intra-op threads independently on the same checkpoint, model IDs and deterministic test sample. Start with `--tile MODELS ROWS THREADS` repeated. Cap threads by available affinity and record actual runtime, pairs/s, peak RSS and setup time. Avoid oversubscribing BLAS and PyTorch when benchmarking concurrent workers.
2. Separate backbones and views. For mixed runs, choose panel IDs that cover every backbone and both ranks. For light backbones, test larger tiles and a shared resident FP32 test cache if RAM allows. For convolutional/recurrent models, test smaller row tiles and profile activation copies and threading before trying FP32 CPU compilation. Record cold compile cost and warm rates separately.
   Use builder `--parallel-sweep` to compare one worker × four threads, two × two, and four × one, including host-resident FP32. Use aggregate pairs/s to select concurrent workers.
3. Score the full test for the best admissible candidate. Run [compare_client_eval_cpu.py](../../../scripts/compare_client_eval_cpu.py) with the CPU and reference JSON receipts. It checks run, test, weights, IDs and class support and reports per-model CM differences and all ten pooled metric deltas. For an exact prediction claim, compare paired predictions on fixed rows, since equal CMs can hide swaps. Keep any precision/backend change provisional until its parity criterion passes.
4. Estimate full-job time from full-test shard seconds/model × 5,343, plus setup per session. Use disjoint ID ranges, commit each CM shard with its receipt, and resume missing ranges only. Cache and mmap shared data on each host. Bound concurrent workers by CPU and RAM. A sampled sweep receipt is evidence for choosing a tile, not an evaluation result.
