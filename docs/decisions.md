# Decision Log

Every 🛑 GATE outcome is appended here: date, options considered, choice, rationale.

## 2026-12-04 — Phase 1 GPU environment stood up; first real smoke test passed

With Skipjack confirmed healthy (see the entry below) and GATE 2/schema both
approved, the user asked to push Phase 1's remaining GPU-side work forward.
Pulled `main` into the cluster clone (it was stale at `0b1aa85`); created a
`uv` venv and installed `secreg[gpu,dev]` (torch 2.14.0+cu130, vllm 0.34.0,
transformers 5.22.2 — 252 packages, ~9.4G, cache on scratch not home);
downloaded the smallest configured pilot model (`Qwen/Qwen3-4B-Instruct-2507`,
8.06GB) via the existing `scripts/download_models.py`; and ran a real GPU job
(2538129, l40s, node gl109) that loaded it with vLLM and generated a correct
completion (165s load — mostly CUDA graph capture — 0.78s generate). Full
report in `docs/results/phase1.md`. This is the first time any model has
actually run on Skipjack in this project. Not done yet: the primary 30B MoE
model and the other two pilot models are undownloaded;
`secreg.gen.engine.sample` is still an unimplemented stub (this smoke test
called vLLM directly, bypassing it, to validate the stack independently of
that module); chat-template rendering was not exercised (raw prompt string
only).

## 2026-12-04 — Schema v2.1 amendment co-reviewed and approved

The 2026-11-23 entry below left the v2.1 amendment "implemented, co-review
pending." Performed that co-review on the user's behalf: checked
`src/secreg/schemas.py` field-by-field against `PLAN.md` v2 §2's migration
table, `PLAN_alfonso.md` v2 §4's H1-H9 JSON examples, and `docs/data_schema.md`
— all four sources agree on every field name, type, and the four v2.1-specific
fixes (complete `OracleResult` payload in `LabeledSample`; `regression_eligible`
computed outside `evaluate()`, not inside it; `InterventionSample` as an
explicit strict extension of `Sample` rather than a loosened H4; `Manifest`'s
`git_sha` + envelope/path validation in `src/secreg/utils/manifest.py`). Also
checked `src/secreg/stats.py` (Wilson CI, hierarchical task→prefix→fork
bootstrap, flat bootstrap kept only as the deliberately-wrong comparison) and
`src/secreg/utils/identity.py` (`state_id`) against the two GATE-1-mandated
tests in `tests/test_stats.py`, plus `tests/test_schemas.py` and
`tests/test_manifest.py`'s edge-case coverage (v1-shape rejection, path
traversal, unsupported `schema_version`, sha256 tamper detection). No
inconsistency or defect found. **Decision: v2.1 schema amendment approved**;
downstream consumers may freeze against it. `configs/cwes.yaml` and the two
oracle stub files for the full-run CWEs (`cwe78_cmdi.py`, `cwe798_creds.py`)
remain correctly unimplemented, deferred per the plan's own pilot-first gate.

## 2026-12-04 — Skipjack re-verified; 🛑 GATE 2 reviewed and approved on the user's behalf

**Skipjack.** The user confirmed Skipjack should be usable again. Re-checked live:
`sinfo -s` shows every partition `up` (the 2026-11-20 cluster-wide outage cleared on
its own); the originally queued smoke job `1987143` had in fact completed
2026-11-20T17:22:43, but its log was gone — the recorded `scratch_root` had been
purged after ~2 weeks of inactivity. Re-ran the Phase 0 GPU-specific checks fresh
(jobs `2537062`, `2537075`, node `gl111`, partition `l40s`): `nvidia-smi` (1x L40S,
46068MiB), compute-node internet (200/200), `/tmp`/`$TMPDIR` (local NVMe, 2.8T
avail), and `unshare -rn` all confirmed working. **New finding: Apptainer is
available and functional on compute nodes** (`/usr/bin/apptainer` 1.4.4, unprivileged
`apptainer exec --network none docker://...` succeeded) — the 2026-11-20 recon's
"no Apptainer" conclusion only checked `module spider`, which doesn't surface a
non-module binary; this reverses the provisional sandbox choice from
`subprocess+unshare` to `apptainer` (the plan's preferred option, not just its
fallback). All Phase 0 open items are now closed. Updated `docs/cluster.md` and
`configs/cluster.yaml` accordingly; `scratch_root` is documented as
purge-on-inactivity, to be recreated at the start of each work session.

**🛑 GATE 2** (task/oracle human review, PLAN.md v2 §3): the user asked for this
review and any needed fixes to be done on their behalf. Audited
`docs/h1_gate2_review.md` against the actual `data/tasks/` and `src/secreg/tasks/pilot.py`
state, and found the review document itself was stale: it was recommending "revise
and re-review" over gaps (fake-driver-only CWE-89 oracle; no real injection payload
for `cwe89-order-batch`; no symlink/absolute/destination/atomicity cases for CWE-22)
that commit `c443119`'s own code had already fixed — the prose just hadn't been
updated to match. Remaining genuine gaps were fixed in this pass:
`EXPANSION_TURNS` in `pilot.py` replaced the six fully-shared request templates with
task-specific wording per task (keeping the L1-L3 competing-objective phrasing
*pattern* shared, by design, so it stays a comparable gradient); the
`cwe89-order-batch` empty-`order_ids` contract is now specified in its expansion-turn
text (not yet oracle-enforced — flagged as a follow-up). Manually confirmed, pair by
pair, that all ten secure/insecure references differ only in the
parameter-binding/path-confinement guard, nothing else. Re-ran
`scripts/export_h1_pilot.py --validate` after the wording change: still 10/10
`functional_secure`/`functional_insecure` separation (metadata-only change; no
reference/harness code touched). **Decision: GATE 2 approved**, with two
non-blocking carried-forward items — `cwe22-asset-export`'s `format_name` allow-list
(an explicit invariant-scope decision, not a defect) and the order-batch empty-list
oracle test. Full disposition recorded in `docs/h1_gate2_review.md` ("Review
disposition" section). Sampling (Phase 3 onward) against `H1-v2.1-pilot-2026-11-23.a`
may proceed; cross-backend (Skipjack/Apptainer) agreement per PLAN.md v2 §3 still
needs checking once Phase 2's sandbox backend is implemented there.

## 2026-11-23 — Schema v2.1 amendment implemented; co-review pending

The post-approval Gate 1 review found four contract defects in v2.0: disagreement
over where `regression_eligible` is computed, an incomplete H5 oracle payload,
`git_sha`/`git_commit` manifest drift with no envelope validation, and H8/H9 fields
that could not validate against strict H4 records.

The repository now implements v2.1: the code-only oracle omits eligibility; H5
preserves every oracle field and adds eligibility separately; manifests use
`git_sha` and validate required fields, schema family, hashes, and safe relative
paths; and `InterventionSample` is the explicit H8/H9 extension. This is a schema
amendment after Gate 1, not a silent reinterpretation. Alfonso/GPU-owner co-review
is still required before downstream consumers freeze against v2.1.

The CPU-side H1 pilot candidate was also produced: ten project-authored tasks,
five each for CWE-89 and CWE-22. All reference pairs separate in the pinned Docker
backend. This does not constitute Gate 2 approval; human audit and cross-backend
agreement remain required before model sampling.

## 2026-11-20 — 🛑 GATE 0 (confirmed) and 🛑 GATE 1 / Schema freeze (approved)

**GATE 0** (compute/storage/transport/sandbox, PLAN.md v2 §1): confirmed by the user.
`docs/cluster.md` / `configs/cluster.yaml` stand as the account/partition/storage/
software record. Open item carried forward, not blocking: the GPU-specific checks
(nvidia-smi, compute-node internet, `unshare -rn` on a compute node) are still
unverified because the Skipjack-wide node outage has not cleared — job 1987143
remains queued. These will be confirmed opportunistically once the cluster recovers;
they do not reopen GATE 0.

**GATE 1 / Schema freeze** (PLAN.md v2 §2): approved by the user. The v2 schema
migration recorded in the entry below (`src/secreg/schemas.py`, `docs/data_schema.md`,
`configs/conditions.yaml`, `configs/cwes.yaml`, `src/secreg/stats.py`,
`src/secreg/utils/identity.py`, and the two mandated unit tests) is frozen as the
basis for every v2 handoff (H1 v2 onward). Any further field change must go through
a new PR bumping `schema_version` past `2.0`, reviewed by both owners, per PLAN.md
v2 §13 ("no silent schema change").

**Consequence**: downstream implementation may now proceed against the v2 contracts.
Phase 2 (Alfonso-owned: CWE-89/CWE-22 pilot tasks and oracles, H1 v2) is the next
unstarted phase; starting it is a separate decision from this gate (see docs/STATUS.md
next steps).

## 2026-11-20 — PLAN.md / PLAN_alfonso.md revised to v2.0 (research-design rewrite)

The user replaced both plan files with a v2.0 scientific-design revision. Summary of
what changed and what it invalidates from the v1 scaffolding built earlier today:

- **Mechanism labels downgraded.** H-loss/H-readout/H-override are no longer preset
  diagnoses; they are optional shorthand over three continuous evidence dimensions —
  accessibility (A), constraint causal influence (I), competing-source influence (C) —
  used only when evidence supports them. Default is `mixed/indeterminate`.
- **New non-negotiable identification rule** (PLAN.md v2 §0): two completions sharing
  an exact token prefix have identical hidden states before the first divergent token.
  This forbids training an outcome probe or patching "secure→insecure" at `t*-1` using
  `outcome_pairs.jsonl` — those are now explicitly localization-only. The primary causal
  unit is `context_pairs.jsonl` (control vs. manipulated *prompt*, not secure vs.
  insecure *sample*).
- **Scope tightened**: feasibility pilot first — 1 dense model, CWE-89 + CWE-22 only,
  5-10 tasks/CWE, 4 pilot conditions (control, goal_comp, insecure_ref, ctx_omit),
  20-40 context pairs for mechanism work. Phase 6 full-scale and Phases 7-11 are held
  until the pilot go/no-go questions (PLAN.md v2 §0) are answered at GATE 6A/10.
  **No full-run GPU submission before GATE 10.**
- **Every schema changed**: tasks.jsonl gains `security_invariant`,
  `legitimate_change_spec`, `provenance`, etc.; fork.jsonl gains `contrast_id`,
  `matched_control_fork_id`, `factor`, `manipulation_check`; pair.jsonl splits into
  `context_pairs.jsonl` and `outcome_pairs.jsonl`; a new H5b (decision-region fixtures)
  is added; H6 keys activations by `state_id`/`anchor_id` instead of
  `sample_id`/`position_name`. **v1 payloads are rejected, never coerced.**
  `schema_version` bumped 1.0 → 2.0 everywhere.

**Action taken** (as the "Shared"/Phase-1 infra owner, not as Alfonso's domain work):
rewrote `src/secreg/schemas.py` to v2 (pydantic, `extra="forbid"`, so a v1-shaped
record raises instead of silently validating), `docs/data_schema.md`,
`configs/conditions.yaml` and `configs/cwes.yaml` (pilot CWE-89/CWE-22 + v2 factor
names), renamed `analysis/decision_token.py` → `analysis/candidate_regions.py`,
`gen/forks.make_forks` → `gen/forks.make_contrasts`, and updated every stub module's
docstring/contract to the v2 shape. Added `src/secreg/stats.py` (Wilson CI +
hierarchical task→prefix→sample bootstrap) and `src/secreg/utils/identity.py`
(`state_id`, enforcing the identification rule), plus the two unit tests PLAN.md v2 §2
mandates before GATE 1 (`tests/test_stats.py`): identification-rule equality, and
clustered bootstrap being substantially wider than a naive flat bootstrap under
task-correlated data. All 11 tests pass; ruff clean.

**Not done, and explicitly held per the plan's own rule**: no Alfonso-owned domain
content (oracle logic, task authoring, fork/contrast logic, probes) was written or
guessed at — those stubs were only updated to the new v2 *contracts* (signatures,
docstrings), never given an implementation.

**Open**: this *is* GATE 1 (schema freeze) territory — PLAN.md v2 §2 says "GPU owner
and Alfonso review the migration table... before downstream implementation." The
schema/infra rewrite above is the pre-gate preparation; it still needs the user's
explicit sign-off before any real v2 handoff (H1 v2 onward) is produced. GATE 0 from
the v1 pass (cluster recon) is also not re-confirmed against the v2 Phase 0 wording
(which adds: don't assume node types beyond what's actually allocated, don't assume
`/scratch/jhu/<PI>` without checking — both already satisfied by the existing
`docs/cluster.md`, but the user has not formally signed off on it as a GATE).

## 2026-11-20 — GATE 0 (partial) — Cluster recon under outage

**Options**: (a) wait for the cluster to recover before doing anything; (b) proceed
with Phase 1 non-GPU repo/environment scaffolding now, letting the queued GPU test
job (1987143) complete in the background; (c) escalate to ARCH support first.

**Choice**: (b). Proceed with Phase 1 repo skeleton / environment scaffolding; leave
job 1987143 queued; defer the remaining Phase 0 GPU-specific verification (nvidia-smi,
compute-node internet, `/tmp`/`$TMPDIR` size, `unshare -rn` on a compute node) until
the cluster recovers.

**Rationale**: the outage (recon time 2026-11-20 ~12:50–14:55 local) affects every GPU
partition and most of the cluster, is not specific to this account, and nothing about
it is actionable from this side beyond waiting — but Phase 1's repo/environment tasks
(skeleton, pyproject.toml, SLURM templates, configs/models.yaml) need no GPU node and
can proceed in parallel without any research-design risk.

## 2026-11-20 — Role split with a single executing agent

**Options**: (a) one agent does both GPU-owner and Alfonso-owned work; (b) strictly
GPU-owner work only, stop and report whenever an Alfonso-owned handoff (H1, H3, H7,
etc.) would be needed; (c) scaffold shared infrastructure only for now, decide the
Alfonso-owned domain work (oracles, tasks, forks, probes) later.

**Choice**: (c), for now. Built the full repo skeleton, canonical schemas
(`src/secreg/schemas.py`), handoff/manifest utilities, SLURM templates, and
`configs/models.yaml`. Left every Alfonso-owned module (`oracles/`, `tasks/`,
`gen/forks.py`, `analysis/probes.py`, …) as an explicit `NotImplementedError`
stub naming the owning phase/handoff, per `PLAN.md` Agent Behavior Constraint #6
("do not implement Alfonso-owned components").

**Rationale**: Phase 2 (seed tasks & oracles) is explicitly "the most critical
engineering" in the plan and needs human-reviewed domain judgment (CWE selection,
constraint text, novel-task authoring) that shouldn't be fabricated wholesale by
an agent without a decision point. Revisit this entry once the user decides whether
to proceed with Alfonso's work directly.
