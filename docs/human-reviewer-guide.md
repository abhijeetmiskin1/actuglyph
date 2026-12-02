# ActuGlyph Blind Human Reviewer Guide

## Purpose
This guide supports independent blind human auditing of ActuGlyph visual tasks (`runs/human-audit/blind_review.jsonl`) to verify that:
1. Every public diagram is visually legible and unambiguous to a human engineer.
2. Human answers agree with ActuGlyph's dual-engine geometric certificates.
3. No hidden ground-truth hints leak into the public image or prompt.

## Strict Blindness Rules
- Reviewers MUST view **only** the public image, question text, and answer options (served via Research Studio's **Blind Human Review** tab or `GET /v1/review/next`).
- Reviewers MUST NOT inspect `private/tasks.jsonl`, `private/proof_overlays/`, or `private/witnesses/` prior to locking their submissions.
- Each reviewer must use a unique `reviewer_id` (e.g., `rev-01`, `rev-02`). Duplicate submissions for the same `(reviewer_id, public_task_id)` are rejected with HTTP 409.

## How to Run a Review Session
1. Start the local Research Studio backend:
   ```bash
   .venv/bin/actuglyph serve --host 127.0.0.1 --port 8000
   ```
2. Open the local Studio URL in a browser and select the **Blind Human Review** tab.
3. For each item:
   - Inspect the physical geometry, motion arrow or rotational sweep, and stated minimum clearance requirement.
   - Select the single best answer option (`A` or `B`).
   - Record confidence (`high`, `medium`, or `low`).
   - Toggle `ambiguity_flag` if any visual overlap, label collision, or unclear constraint prevents confident judgment, and add a brief comment.
4. Submit at least **20–48** blind items across mechanisms (translation, rotation, dependency planning).

## Computing Agreement After Review
After reviews are locked in `runs/human-audit/submitted_reviews.jsonl`, run the single resume acceptance script to compute human-vs-certificate agreement and inter-annotator agreement:
```bash
.venv/bin/python scripts/resume_acceptance.py
```
You can also query `GET /v1/review/agreement` on the running backend for live agreement statistics.
