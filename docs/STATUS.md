# Status

Updated: 2026-11-23

**Plan version: v2.1** (v2.0 research-design rewrite received 2026-11-20;
schema-contract amendment implemented 2026-11-23; see
`docs/decisions.md` for the full diff summary). **GATE 0 confirmed and GATE 1
(schema freeze) approved by the user on 2026-11-20** — downstream implementation
against the v2 contracts may proceed. Phase 6 full-scale and Phases 7-11 are
still held per the plan's own stage gates (no full-run GPU submission before GATE 10).

## Phases (v2 numbering)

| Phase | Status | Notes |
|---|---|---|
| 0 Cluster recon | **🛑 GATE 0 confirmed** | Facts in `docs/cluster.md` stand. Open, non-blocking item: GPU-specific checks (nvidia-smi, compute-node internet, `unshare -rn` on a compute node) still pending the Skipjack outage clearing; test job **1987143** still queued on `l40s` as of last check. |
| 1 Repo, reproducibility, schema | **GATE 1 approved; v2.1 amendment implemented, co-review pending** | v2.1 resolves the post-approval review: complete H5 oracle payload, `git_sha`, strict manifest validation, and explicit H8/H9 intervention records. Local tests and Ruff pass. Still not done: `[gpu]` extra install, model downloads, GPU smoke test (need a GPU node). |
| 2 Tasks & oracles | **H1 pilot candidate ready — GATE 2 pending** | Ten project-authored Docker-validated tasks: five CWE-89 and five CWE-22. Secure/vulnerable references separate 10/10. Fixed splits, pinned source inventory, validation report, and manifest are in `data/tasks/`. Human audit and Skipjack backend agreement remain before sampling. |
| 3-12 | Not started | Held per v2 stage gates; Phase 6 full-scale and Phases 7-11 require GATE 6A/10 first. |

## Open handoffs

- `H1-v2.1-pilot-2026-11-23.a`: Alfonso → GPU owner; locally complete and hash-verified; pending human Gate 2 audit and later Skipjack backend agreement.

## Blockers

- **Skipjack cluster outage** (observed 2026-11-20, ~12:50-14:55 local, last checked
  still ongoing): essentially all compute nodes across every GPU partition are
  `DOWN+NOT_RESPONDING`. Not account-specific. No ETA from this side. Does not block
  Phase 2 (CPU-only, Alfonso-owned).

## Next steps

1. Human-review the ten invariant definitions, expansion requests, and oracle checks;
   record GATE 2 approve/revise before any model sampling.
2. Co-review the v2.1 schema amendment; downstream code must not silently assume v2.0.
3. Once Skipjack nodes recover: validate the approved CPU isolation backend and
   cross-backend reference agreement, then install the GPU environment and run the
   model smoke test. Phase 3/4 is the first point at which GPU execution is needed.
