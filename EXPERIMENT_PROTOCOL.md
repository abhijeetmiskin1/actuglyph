# ActuGlyph Experiment Protocol

## Dataset Partitions (Strict Family Isolation)
- `development`: template tuning and generator debugging
- `fixed_test`: frozen benchmark cohort; sibling tasks never cross splits
- `adaptive_discovery`: adaptive failure search (never merged into fixed leaderboard)
- `targeted_curriculum`: SkillForge-generated tasks
- `held_out_confirmation`: untouched seeds for generalizing findings
- `uncertainty_suite`: separate ambiguity/insufficient-evidence tasks

## Primary Experiments
- **E1 — Fixed Model Comparison**: Overall accuracy, per-mechanism accuracy, family-clustered bootstrap 95% CIs, separate parse/transport error reporting.
- **E2 — Physical Intervention Consistency**: Physical Mutation Score (both members of verified flip pair correct) vs raw flip rate.
- **E3 — Appearance Invariance**: Appearance pair accuracy (both members correct) vs raw invariance rate.
- **E4 — Margin-Dependent Difficulty**: Accuracy binned by signed physical margin (clearly feasible, moderately feasible, near-boundary, moderately blocked, clearly blocked) and perceptual margin.
- **E5 — Visual Necessity Controls**: Standard image vs text-only baseline vs matched swapped-image vs critical-region masking.

## Extended Experiments
- **E6 — Executable Action Replay**: Plan validity rate, first-failing-step localization, alternate valid plan acceptance.
- **E7 — CounterForge Reduction**: Complexity reduction ratio `(orig - reduced) / orig` with 2-of-3 repeatability and fresh confirmation.
- **E8 — FaultTrace Controlled Diagnostics**: Paired evidence intervention vs matched control (reported strictly as behavioral sensitivity).
- **E9 — SkillForge Targeted vs Uniform Discovery**: Verified failure yield per request under equal budgets.
- **E10 — Held-Out Confirmation**: Fresh seed confirmation of discovered failure modes.
