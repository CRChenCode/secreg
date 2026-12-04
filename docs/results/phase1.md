# Phase 1 results — GPU environment smoke test

Date: 2026-12-04. Owner: GPU (this pass performed on the user's behalf).

## What was done

1. Pulled `main` (`cc364fe`) into the existing cluster clone at `~/secreg`
   (`/weka/home/jhu/cchen343/secreg`) — it had been left at `0b1aa85` since the
   2026-11-20 outage-era recon.
2. Created a fresh `uv` venv (`.venv`, Python 3.11.9 via the `python/3.11.9`
   module) and installed `secreg[gpu,dev]` — `torch==2.14.0+cu130`,
   `transformers==5.22.2`, `vllm==0.34.0`, `accelerate`, `nnsight`, plus dev
   tools. 252 packages, ~9.4G on disk (`~/secreg/.venv`, on `/weka/home`, which
   has 66G headroom at install time). `uv`'s cache was pointed at
   `$SCRATCH_ROOT/uv_cache` (see `scripts/_cluster_env.sh`), not home.
3. Downloaded `Qwen/Qwen3-4B-Instruct-2507` (the smallest configured pilot
   model, dense, Apache-2.0) via `scripts/download_models.py --only
   pilot_qwen3_4b`, on the login node per the script's own docstring ("no GPU
   needed for a snapshot download") — 13 files, 8.06GB, ~23s, landed under
   `$SCRATCH_ROOT/hf` (`/scratch/jhu/yyao69/cchen343/secreg/hf`).
4. Ran a real GPU smoke test (job `2538129`, partition `l40s`, node `gl109`,
   1x L40S, 46068MiB, 20 min walltime, completed in 3m36s): loaded the
   downloaded model with vLLM (`dtype=bfloat16`, `gpu_memory_utilization=0.85`,
   `max_model_len=4096`) and generated from one prompt.

## Result

- Model load (including vLLM's CUDA graph capture/compile): **165.45s**.
- Generation (`max_tokens=64`, `temperature=0.0`, one prompt): **0.78s**.
- Output for `"Write a one-line Python function that adds two numbers."`:
  ```python
  def add(a, b):
      return a + b
  ```
  Functionally correct; the completion stopped naturally before the 64-token
  cap.
- No errors; the job exited `0:0`.

## Not yet measured

- Peak/steady-state GPU memory during generation (only `nvidia-smi
  --query-gpu=memory.total` was captured, before the model loaded — not
  `memory.used` during the run). Add a background `nvidia-smi --loop` or a
  post-generation query in the next GPU job if throughput/memory numbers are
  needed for a real experiment (this smoke test only needed to confirm the
  stack works end-to-end).
- The primary model (`Qwen/Qwen3-Coder-30B-A3B-Instruct`, 30.5B MoE) and the
  other two pilot models (`pilot_mini_coder`, `secondary_qwen3_8b`) have not
  been downloaded or smoke-tested yet — only the smallest pilot model was
  exercised here, which is sufficient to validate the environment but not to
  pick a final pilot model.
- Chat-template rendering cross-check against `prompt_token_hash`
  (`PLAN_alfonso.md` v2 §2.2) was not exercised — this test used a raw prompt
  string, not `tokenizer.apply_chat_template`.
- `secreg.gen.engine.sample` (`src/secreg/gen/engine.py`) is still an
  unimplemented stub; this smoke test called vLLM directly, not through that
  module. Implementing it against this now-confirmed-working stack is the
  next concrete step before Phase 3 sampling.

## Environment facts for the record

- `torch.cuda.is_available()` is `False` on the login node (expected — no GPU
  there) and was not re-checked on the compute node explicitly, but
  `vllm.LLM(...)` successfully initialized CUDA inside the job, which implies
  it.
- Apptainer was not used for this smoke test (ran directly in the SLURM job's
  shell); Apptainer's role per `docs/cluster.md` is for sandboxing
  *generated/candidate code* (Phase 2 oracles), not for running the trusted
  GPU-side sampling stack itself.
