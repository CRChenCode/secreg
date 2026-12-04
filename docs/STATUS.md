# Status

Updated: 2026-12-04

**Plan version: v2.1** (v2.0 research-design rewrite received 2026-11-20;
schema-contract amendment implemented 2026-11-23, co-reviewed and approved
2026-12-04; see `docs/decisions.md` for the full diff summary). **GATE 0
confirmed, GATE 1 (schema freeze) approved 2026-11-20, and GATE 2 (task/oracle
review) approved 2026-12-04** — downstream implementation against the v2
contracts, and model sampling against the H1 pilot handoff, may both proceed.
Phase 6 full-scale and Phases 7-11 are still held per the plan's own stage
gates (no full-run GPU submission before GATE 10).

## Phases (v2 numbering)

| Phase | Status | Notes |
|---|---|---|
| 0 Cluster recon | **🛑 GATE 0 confirmed; fully closed 2026-12-04** | The 2026-11-20 outage cleared on its own; re-verified live (jobs 2537062/2537075 on `gl111`): nvidia-smi, compute-node internet, `/tmp`/`$TMPDIR`, and `unshare -rn` all confirmed. New finding: Apptainer is available and working on compute nodes (missed by the original `module spider`-only check) — sandbox backend choice updated from `subprocess+unshare` to `apptainer`. See `docs/cluster.md`. No open items remain. |
| 1 Repo, reproducibility, schema | **GATE 1 approved; v2.1 amendment co-reviewed and approved 2026-12-04; GPU smoke test passed 2026-12-04** | v2.1 resolves the post-approval review: complete H5 oracle payload, `git_sha`, strict manifest validation, and explicit H8/H9 intervention records — verified field-by-field consistent across `PLAN.md`/`PLAN_alfonso.md`/`schemas.py`/`data_schema.md`, no defects found. `[gpu]` extra installed on Skipjack (torch 2.14/cu130, vllm 0.34.0); `pilot_qwen3_4b` downloaded and smoke-tested end-to-end with vLLM on an L40S (job 2538129: 165s load, 0.78s generate, correct output). Local tests and Ruff pass. See `docs/results/phase1.md`. Still not done: `secreg.gen.engine.sample` is still a stub (smoke test called vLLM directly); the primary (30B MoE) and other two pilot models are not yet downloaded. |
| 2 Tasks & oracles | **🛑 GATE 2 approved 2026-12-04** | Ten project-authored Docker-validated tasks: five CWE-89 and five CWE-22, re-validated 10/10 `functional_secure`/`functional_insecure`. Expansion requests are now task-specific (were shared boilerplate); all ten reference diff pairs manually confirmed security-only; `cwe89-order-batch`'s empty-`order_ids` case is now oracle-tested (SQLite accepts `IN ()`, both references agree, no divergence). One non-blocking follow-up carried forward: `cwe22-asset-export` format allow-list (scope decision, not a defect). Full disposition in `docs/h1_gate2_review.md`. Skipjack backend (Apptainer) cross-check still needed before sampling runs on-cluster. |
| 3-12 | Not started | Held per v2 stage gates; Phase 6 full-scale and Phases 7-11 require GATE 6A/10 first. |

## Open handoffs

- `H1-v2.1-pilot-2026-11-23.a`: Alfonso → GPU owner; locally complete, hash-verified, and GATE 2-approved. Pending: Skipjack (Apptainer) backend agreement before on-cluster sampling.

## Blockers

None currently. The Skipjack cluster-wide outage (2026-11-20) cleared on its own and
was re-verified healthy on 2026-12-04.

## Next steps

1. Implement the Apptainer sandbox backend for Phase 2 on Skipjack (now confirmed
   available) and check cross-backend (Docker vs. Apptainer) reference agreement.
2. Implement `secreg.gen.engine.sample` (currently a stub) against the now-verified
   vLLM stack, using chat templates (not raw prompt strings) and recorded seeds.
3. Download and smoke-test the remaining models in `configs/models.yaml`
   (`primary`, `pilot_mini_coder`, `secondary_qwen3_8b`) before committing to one
   for the Phase 3 baseline screen.
4. Begin Phase 3 (baseline screen, N=20 single-turn completions per task/model)
   against the approved H1 pilot handoff.
