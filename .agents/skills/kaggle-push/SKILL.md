---
name: kaggle-push
description: Choose accounts and push Kaggle kernels through the shared guard and the machine-wide kernel registry, which records every push. Use for picking a GPU/CPU slot, launch waves, continuations, finding which kernel runs where or who collects it, and kernels stuck in QUEUED.
---

# Kaggle kernel push

Every push on this host goes through `scripts/push_guard.py`: the saved-account launcher (`kaggle_as.py <user> -- kaggle kernels push`),
`guarded_cli.py`, `guarded_push(account, api, ...)` and project dispatchers that load the guard. The guard serializes pushes and
appends each attempt to the **registry** (`scripts/kernel_registry.py`, file `~/.kaggle/kernel-registry/events.jsonl`): exact
`owner/slug/version`, accelerator, project, calling script, `KAGGLE_KERNEL_TAG`. Kaggle web UI, direct MCP writes and other
machines bypass both; record such a kernel with `backfill` before relying on `slots`.

The registry is the inventory. Read it to find out what runs where:

```
R=~/project/experiment/.agents/skills/kaggle-push/scripts/kernel_registry.py
python $R slots  --owner A B --refresh --quota quota.json   # GPU x/2, CPU count, quota, flags per account
python $R active --kind gpu --refresh                         # open kernels: exact ref, status, age, project, collector
python $R show <slug | owner/slug | owner/slug/version>       # full history of one kernel
python $R note <owner/slug/version> --collector <job> --purpose "<cell>"
python $R status <owner/slug/version> ...                     # refresh named refs only
python $R backfill --owner A ... --scan <runs dirs>           # adopt kernels pushed outside the registry
```

`--refresh` queries only open refs whose status is older than `--max-age` (900 s): one call per second, one owner at a time, an owner
stops after three 404/429. Mass status scans get the host throttled: Kaggle then answers 404 for every kernel, the collectors'
reads included. Query the registry's open refs only; a run of 404s means wait for recovery before any push.

## Push a kernel

1. **Pick the account from `slots`.** An account is free only when its row has no `UNVERIFIED` (open ref without a current status)
   and no `NO_BACKFILL` (kernels from before the registry not yet adopted). GPU limit is 2 batch sessions; a second slot needs the
   quota for both sessions. Add live quota (`kaggle_quota.py --out`), the private input's access and checkpoint ownership. Count
   other projects' kernels: the registry is shared.
2. **Tag and push through the guard.** Set `KAGGLE_KERNEL_TAG=<project>:<cell>` for the push. Give every kernel a distinct slug from
   different word stems (`amber-harbor`, `quiet-lattice`), also between seeds and sessions of one run; keep the run directory
   inside the notebook unchanged and record slug → run in the project ledger.
3. **Confirm the version.** The push counts once `active` shows its exact `owner/slug/version`. An ambiguous reply (timeout,
   missing version) needs `status`/`show` on that ref before any retry: the owner's own `Permission 'kernels.get' was denied`
   means the kernel was never created, so archive the intent and push again.
4. **Name the collector.** `note <exact> --collector <job>`: one collector per exact ref. Done when `active` shows the
   ref with its collector.

Paused accounts: the guard refuses any account listed in `~/.kaggle/kernel-push-locks/paused-accounts.txt` (owner decision;
running kernels there still finish and are collected). Leave paused accounts out of slot selection.

Guard spacing: an account waits **10 min** after its previous push; across accounts **10 s** between two verified CPU pushes, **1 min**
for other pairs and recovered interrupted pushes. Status, pull and quota calls continue during the wait.

## Launch waves

- One eligible kernel per collaborator account before any second slot; push an account's second kernel only after its first shows
  RUNNING. Pace first slots one account at a time (owner 30/11/2026: 28 pushes in 3 minutes with near-identical slugs ended mostly
  QUEUED and were cancelled).
- Kaggle's [Terms of Use](https://www.kaggle.com/terms) limit each person to one active account. Collaborators submit with their
  own credentials; a restricted account is unavailable until Kaggle Support resolves it.

## Continuations

- When the exact predecessor reaches `COMPLETE`, persist its completion time (first verified `COMPLETE` if Kaggle gives none).
- Pull and audit at once. The final checkpoint (state files + config) is pulled for every COMPLETE or ERROR kernel (owner
  04/12 + 05/12/2026), verified (exit 0, SHA-256) and handed to backup; the run counts as collected only with the local checkpoint
  and its backup receipt. Outputs left only on Kaggle are lost with the account.
- Push the continuation after the audit passes and **≥ 15 min** after the recorded completion, manual or automated, any owner.

## Long QUEUED

- The collector records push time, first status, accelerator, quota and the account's open sessions at submission, then the last
  QUEUED and first RUNNING on its polling cadence. Keep local guard waits, remote queue and `QUERY_ERROR` apart.
- Compare kernels of the same window and accelerator first, and whether the long queue is a second slot. Keep one accepted
  version; queue time alone never justifies cancel, re-push or an account change. A support report carries the exact ref,
  accelerator, push time, status timeline and comparable runs.

## Cancel a kernel

Cancel only on the owner's decision, after the replacement (if any) is accepted. Neither API nor MCP can cancel a CLI-pushed
kernel: `cancel_notebook_session` needs a `kernelSessionId` that no read returns. Delete the kernel instead (verified 07/12/2026 on
a QUEUED kernel; quota unchanged):

1. Check that it holds no output or checkpoint you must keep: deletion removes every version.
2. `kaggle_as.py <owner> -- kaggle kernels delete -y <owner>/<slug>` → `deleted successfully`.
3. Verify: `kaggle kernels status` now answers `Permission 'kernels.get' was denied`; GPU quota (`kaggle_quota.py --users <owner>`)
   matches the value before the push.
4. Close the ref in the registry so `slots` stops counting it: append
   `{"at": ..., "exact": "<owner>/<slug>/<v>", "kind": "status", "status": "CANCELLED", "note": "<why>"}` to `events.jsonl`.
   Move the ref to the project ledger's archive with the replacing exact ref.
