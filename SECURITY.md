# Security Policy

## Reporting a vulnerability

Please do **not** open a public GitHub issue for security problems. Report them privately to the
repository owner through GitHub's private vulnerability reporting, or by contacting the owner
listed on the repository profile. Include:

- what the issue is and its impact,
- exact steps to reproduce,
- affected version/commit,
- any suggested fix.

We will acknowledge receipt and work on a fix. Please allow a reasonable disclosure window before
public discussion.

## What must never be submitted publicly

- API keys, tokens, or credentials of any kind (model provider keys, GitHub tokens, cloud keys).
- Private evaluation data: hidden reference answers, proof witnesses, certificates, or the
  `private_records.jsonl` of a held-out cohort.
- Personal data of human reviewers, including reviewer identities and unredacted review sheets.
- Machine-specific paths, `.env` files, or internal mission/agent logs.

## Credential handling

- The application reads provider credentials from environment variables only
  (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `LOCAL_VISION_*`). None are required
  for generation or verification; live model evaluation is strictly opt-in.
- `.env` and `.env.*` are gitignored. Never commit a populated `.env`.
- The offline factory (`doctor`, `generate`, `verify`, `reproduce`) runs with no credentials.

## Data privacy boundaries

- Public samples contain images, questions, options, task IDs, and image hashes — **no answers**.
- Evaluator-only fields (`reference_answer`, `valid_answers`, `witness`, `certificate`,
  `primary_validation`, `independent_validation`, `world`, `signed_margin_mm`) must never appear
  in a public export. `tests/adversarial/test_public_sample_leakage.py` enforces this.
- `/v1/tasks/{id}/public` returns only public fields; `/v1/tasks/{id}/witness` returns evaluator
  data and is intended for local/trusted use, not a public deployment.

## Scope

ActuGlyph is a research prototype. It is **not** certified for real-world robot safety or actual
equipment maintenance, and must not be used as the sole basis for physical safety decisions.