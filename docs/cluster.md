# Phase 0 — Cluster Reconnaissance (JHU ARCH Skipjack)

Status: **COMPLETE.** The 2026-11-20 cluster-wide outage cleared; re-verified live on
2026-12-04 (see "Outage resolution and re-verification" below). All Phase 0
acceptance-criteria items are now closed.
Machine-readable facts are in `configs/cluster.yaml`.

## Access
- `ssh cchen343@login.arch.jhu.edu` (key-based, already configured as SSH host `skipjack`).
- SLURM account: `yyao69_super`. QOS: `jhu` (MaxTRESPU `gres/gpu=16` — i.e. at most 16 GPUs in flight at once under this QOS).
- Other QOS exist on the cluster (`jhu2` gres/gpu=32, `jhu4` gres/gpu=64, `a100_condo`, `h200_condo`, …) but `sacctmgr show assoc user=cchen343` only lists `yyao69_super / (any partition) / jhu` — we are not associated with the higher-GPU QOS or any condo QOS. If more concurrent GPU budget is needed later, the PI must request it from ARCH.

## Partitions / node types
| node-type | SLURM partition | gres string | nodes | default walltime |
|---|---|---|---|---|
| l40s | `l40s` | `gpu:l40s:8` | 8 | 3-00:00:00 |
| a100 | `a100` | `gpu:a100:8` | 13 | 3-00:00:00 |
| h100 | `h100` | `gpu:h100:4` | 32 | 3-00:00:00 |
| h200 | `h200` | `gpu:h200:4` | 6 | 3-00:00:00 |
| rtx6000 | `rtx6000` | `gpu:rtx_pro_6000:4` or `:8` | 3 | 3-00:00:00 |
| b200 / b300 | `b200` / `b300` | `gpu:b200:8` / `gpu:b300:8` | 16 / 17 | 3-00:00:00 |
| interactive_gpu | `interactive_gpu` | `gpu:2g.20gb:24` (MIG slices) | 2 | 4:00:00 |

GPU request syntax: `--gres=gpu:<n>` (and, per-type, `--gres=gpu:<type>:<n>`) is accepted by the scheduler — confirmed from the submitted test job's `TresPerNode=gres/gpu:1`. `--gpus` was not tested; no need to, since `--gres` works.

## Storage
- Home: `/home/jhu/cchen343`, mounted via weka (`wekafs1/homejhu`), 94G total / 11G used shared across the whole `/weka/home/jhu` tree — **code and configs only**, per plan.
- Scratch: `/scratch/jhu/yyao69` is the PI-level directory (owned by user/group `yyao69`). Created `scratch_root = /scratch/jhu/yyao69/cchen343/secreg` for this project (with a `logs/` subdir). Whole-cluster scratch fs is 4.5P, 9% used — no near-term pressure.
- `/projects` not checked (not needed yet; mounts on demand per plan, do not `ls` it directly).

## Software environment
- **Apptainer is available on compute nodes** (`/usr/bin/apptainer` 1.4.4-1.el9, `/usr/bin/singularity` symlink) — confirmed 2026-12-04. It is **not** an Lmod module (`module spider apptainer` still finds nothing even now), which is why the 2026-11-20 recon missed it: that check only looked at `module spider`, never `which apptainer` on a live compute node. Verified unprivileged `apptainer exec --contain --net --network none docker://python:3.12-slim python3 -c ...` succeeds (pulls/converts the OCI image and runs with network disabled) — job 2537075, exit 0. **This supersedes the "no Apptainer" conclusion below and the provisional sandbox choice.**
- `unshare` binary exists on the login node and is confirmed working on a compute node too: `unshare -rn true` → OK (job 2537062).
- No `uv` module; install it under `$HOME/.local` via pip or the official installer (both need internet, confirmed reachable from the login node). `anaconda3/2024.02-1` is available as a conda fallback if `uv` setup is awkward on compute nodes.
- Python versions available as modules: 3.8.6, 3.9.15, 3.11.9, 3.13.13. Will target 3.11 unless a dependency forces otherwise.
- Login-node internet: confirmed (`huggingface.co` → 200, `pypi.org` → 200). Compute-node internet: confirmed too (same 200/200, job 2537062).

## Outage resolution and re-verification (2026-12-04)
The 2026-11-20 cluster-wide outage (see historical note below) cleared on its own;
`sinfo -s` on 2026-12-04 shows every partition `up` with a normal mix of
`idle`/`mix`/`alloc`/`drain` nodes (no fleet-wide `down*`). The originally queued
smoke job **1987143** did run and complete (`COMPLETED`, exit `0:0`, node `gl107`,
2026-11-20T17:22:43) once nodes came back, but its stdout log no longer exists: the
scratch path recorded below (`/scratch/jhu/yyao69/cchen343/secreg`) had been removed
by the time of re-verification — `/scratch/jhu/yyao69` now only contains one
`cchen343`-owned directory, a differently-named project
(`agent-oversight-lens`), suggesting Skipjack scratch is purged after a period of
inactivity rather than being permanent. **Do not treat `scratch_root` as durable
across a multi-week gap; recreate it (`mkdir -p`) at the start of each work
session and do not store anything there that isn't reproducible from git.**

Re-ran the GPU-specific checks fresh instead of recovering the old log (jobs
**2537062**, **2537075**, partition `l40s`, node `gl111`):
- `nvidia-smi`: 1x NVIDIA L40S, 46068MiB, driver 580.178.04, CUDA 13.0 — works.
- Compute-node internet: `huggingface.co` → 200, `pypi.org` → 200 — works.
- `/tmp` / `$TMPDIR`: both on local NVMe (`/dev/nvme0n1p4`, 3.5T total, 2.8T avail at check time) — plenty of headroom for cache/scratch spillover.
- `unshare -rn true`: OK.
- `apptainer`/`singularity`: present and functional (see Software environment above) — this is new information, not previously available during the outage-era recon.

**All Phase 0 acceptance-criteria items are now closed; no open items remain.**

## Sandbox approach (revised 2026-12-04)
**Apptainer is available and verified working on Skipjack compute nodes** — use it as
the primary sandbox backend there (matches the plan's *preferred* option, not just the
documented fallback), with `docker` for Alfonso's local machine and `subprocess+unshare`
kept only as an in-cluster fallback if a given image/workflow hits an Apptainer-specific
limitation (e.g. no root inside the container for some image). Phase 2's `sandbox.py`
should implement Apptainer first for the cluster side.

## Historical note: outage at original recon time (2026-11-20, ~12:50–14:55 local)
`sinfo -N -l` showed essentially the entire cluster — every GPU partition (`l40s`, `a100`, `h100`, `h200`, `rtx6000`, `b200`, `b300`, `interactive_gpu`) and most CPU nodes — in state `down*`/`DOWN+NOT_RESPONDING`, with `Reason=Not responding [slurm@2026-11-20T12:50:4x]` on every node checked. Only 4 CPU nodes (`ccl129/141/178/184`, partition `low`) showed `idle`, and only 1 job cluster-wide was in state `R` (running) at the time. The job queue (`squeue`) had hundreds of pending jobs from many different users/accounts stuck on `ReqNodeNotAvail` — not specific to this account, QOS, or job; it looked like a fabric/slurmd-communication incident affecting the whole scheduler fleet. This resolved on its own by the time of the 2026-12-04 re-verification above; no ARCH escalation was ever needed.
