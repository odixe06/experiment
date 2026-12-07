"""Kaggle CPU-only probe of the full-test client eval (owner 05/12/2026: can CPU sessions produce the numbers?).

    python eval_client/src/build_client_eval_cpu_probe.py --owner A --slug S --scenario dagsnet --arm dt --seed 42 --models 4

Builds the GPU DT eval notebook (build-kaggle-gpu-dt.py, same checkpoint restore + receipts + test cache), then turns it into a
CPU notebook. Sweep FP32 tiles on a fixed sample, then score the requested client range on the full split using the
fastest candidate with matching confusion matrices. Keep the sweep and full-test receipts in /kaggle/working/cpu-probe.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path.cwd()
work = root / "runs/client-full-eval-dec05-cpu"
ap = argparse.ArgumentParser()
for k in ("owner", "slug", "scenario", "arm"):
    ap.add_argument(f"--{k}", required=True)
ap.add_argument("--seed", type=int, required=True)
ap.add_argument("--models", type=int, required=True)
ap.add_argument("--first-id", type=int, default=0)
ap.add_argument("--group-size", type=int, default=4)
ap.add_argument("--batch", type=int, default=4096)
ap.add_argument("--threads", type=int, default=2)
ap.add_argument("--probe-rows", type=int, default=32768)
ap.add_argument("--tile", type=int, nargs=3, action="append", metavar=("MODELS", "ROWS", "THREADS"))
ap.add_argument("--parallel-sweep", action="store_true", help="also benchmark 1, 2 and 4 CPU workers and resident FP32")
a = ap.parse_args()
stop_id = a.first_id + a.models
if a.models <= 0 or not 0 <= a.first_id < stop_id <= 5343:
    ap.error("client range must be inside [0, 5343)")
base_tiles = [(a.group_size, a.batch, a.threads), *(a.tile or [(1, 1024, 2), (4, 1024, 4), (8, 2048, 4)])]
if not 0 < a.probe_rows <= 9_347_679 or any(min(tile) < 1 for tile in base_tiles):
    ap.error("invalid row sample or tile")
tiles = [(g, b, t, 1, False) for g, b, t in base_tiles]
if a.parallel_sweep:
    tiles.extend((1, 1024, threads, workers, resident)
                 for workers, threads in ((1, 4), (2, 2), (4, 1))
                 for resident in (False, True))
gpu_dir = root / "runs/client-full-eval-dec04" / f"kaggle-gpu-{a.slug}"
dest = work / "built" / a.slug
if dest.exists() or gpu_dir.exists():
    ap.error("choose an unused slug for this probe")
subprocess.run([sys.executable, "runs/client-full-eval-dec04/build-kaggle-gpu-dt.py", "--owner", a.owner, "--slug", a.slug,
                "--scenario", a.scenario, "--arm", a.arm, "--seeds", str(a.seed), "--seconds", "41000", "--only-shards", "0"],
               check=True)
nb = json.loads((gpu_dir / "eval.ipynb").read_text())
init = "".join(nb["cells"][0]["source"])
for line in ("assert torch.cuda.device_count()==2, 'expected both Kaggle T4 devices'\n",
             "assert all(torch.cuda.get_device_capability(i)==(7,5) for i in range(2)), 'expected T4 sm75'\n",
             "print('GPU_HARDWARE',torch.__version__,torch.version.cuda,[torch.cuda.get_device_name(i) for i in range(2)],flush=True)\n"):
    assert init.count(line) == 1, line
    init = init.replace(line, "")
init = init.replace("from pathlib import Path\n",
                    "from pathlib import Path\nprint('CPU_HARDWARE',torch.__version__,os.cpu_count(),torch.get_num_threads(),flush=True)\n", 1)
restore = "".join(nb["cells"][1]["source"])
start = restore.index("    budget=max(")
stop = restore.index("check=True)", start) + len("check=True)")
restore = restore[:start] + f"""    import numpy as np
    out=Path('/kaggle/working/cpu-probe'); out.mkdir(parents=True,exist_ok=True)
    command=[sys.executable,'eval_client/src/eval_client_models.py','--scenario',{a.scenario!r},'--method',run['method'],
                    '--view',run['view'],'--seed',str(run['seed']),'--ref',run['ref'],
                    '--states',*[str(d/Path(f['path']).name) for f in states],'--sha256',*[f['sha256'] for f in states],
                    '--checkpoint-receipt',str(source/'state-hashes.json'),
                    *(['--config',str(d/'config.json')] if run['config'] else []),
                    '--data-cache',str(source/'cache'),'--backend','cpu',
                    '--model-range',{str(a.first_id)!r},{str(stop_id)!r}]

    def evaluate(tile, path, extra):
        group,batch,threads,workers,resident=tile
        memory_flags=['--resident-test','--resident-fp32'] if resident else []
        subprocess.run([*command,'--group-size',str(group),'--batch',str(batch),'--cpu-workers',str(workers),
                        '--out',str(path),*memory_flags,*extra],check=True,
                       env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads),
                                OPENBLAS_NUM_THREADS=str(threads)))
        with np.load(path.with_suffix('.npz')) as arrays:
            return json.loads(path.with_suffix('.json').read_text()), arrays['cms']

    available=len(os.sched_getaffinity(0))
    candidates=list(dict.fromkeys(
        (min(g,{a.models}),b,min(t,available//workers),workers,resident)
        for g,b,t,w,resident in {tiles!r} for workers in [min(w,available,{a.models})]))
    sample=['--probe-rows',{str(a.probe_rows)!r}]
    baseline=None
    measurements=[]
    for index,tile in enumerate(candidates):
        report,cms=evaluate(tile,out/'sweep'/f'tile-{{index}}',sample)
        if baseline is None:
            baseline=cms
        measurements.append(dict(tile=tile,seconds=report['seconds'],cpu_threads=report['cpu_threads'],
                                 peak_rss_bytes=report['peak_rss_bytes'],setup_seconds=report['setup_seconds'],
                                 pairs_per_second=report['model_test_pairs']/report['seconds'],
                                 exact_cm=bool(np.array_equal(baseline,cms))))
    best=max((row for row in measurements if row['exact_cm']),key=lambda row: row['pairs_per_second'])
    (out/'sweep.json').write_text(json.dumps(dict(tiles=measurements,winner=best),indent=2)+'\\n')
    evaluate(best['tile'],out/'clients-{a.first_id:04d}-{stop_id:04d}',[])
    print('CPU_PROBE_DONE',{a.models},'models',best['tile'],flush=True)""" + restore[stop:]
compile(init, "init", "exec"); compile(restore, "restore", "exec")
nb["cells"][0]["source"] = init.splitlines(keepends=True)
nb["cells"][1]["source"] = restore.splitlines(keepends=True)
nb["metadata"]["kaggle"].update(accelerator="none", isGpuEnabled=False)
meta = json.loads((gpu_dir / "kernel-metadata.json").read_text())
meta.update(enable_gpu=False)
meta.pop("machine_shape", None)
dest.mkdir(parents=True)
(dest / "eval.ipynb").write_text(json.dumps(nb))
(dest / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n")
shutil.rmtree(gpu_dir)
print(dest, a.scenario, a.arm, a.seed, a.models)
