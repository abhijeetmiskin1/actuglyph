# ActuGlyph

## Visual-to-Action Intelligence Engine

**See. Reason. Act. Prove.**

| Field | Definition |
|---|---|
| Project | ActuGlyph |
| Competition | Innodata Frontier AI Hackathon 2026 — Visual Task Factory |
| Domain | Physical AI, multimodal evaluation, computational geometry |
| Core invention | Physical Decision Twin Synthesis |
| Signature method | Physics Mutation Testing |
| Differentiator | Verified physical counterexample minimization and behavioral fault localization |
| Initial application | Industrial mechanical serviceability and constrained assembly reasoning |
| Deliverable | Reusable synthetic visual task factory, independent validators, model evaluation and evidence-backed research report |
| Document version | 1.0 — 2 December 2026 |
| Status | Proposed engineering blueprint; implementation and experimental claims require evidence |

> **One-line pitch:** ActuGlyph automatically creates controlled physical worlds, turns them into verified visual reasoning tasks, and discovers, reproduces and investigates the limitations of frontier AI models.

## Contents

1. [Executive summary](#1-executive-summary)
2. [Problem and opportunity](#2-problem-and-opportunity)
3. [Novelty and competition fit](#3-novelty-and-competition-fit)
4. [Core scientific method](#4-core-scientific-method)
5. [Task families and examples](#5-task-families-and-examples)
6. [Complete feature specification](#6-complete-feature-specification)
7. [Geometry and verification algorithms](#7-geometry-and-verification-algorithms)
8. [System architecture](#8-system-architecture)
9. [Data contracts and interfaces](#9-data-contracts-and-interfaces)
10. [Benchmark and experiment design](#10-benchmark-and-experiment-design)
11. [Application and demo experience](#11-application-and-demo-experience)
12. [Engineering stack and repository](#12-engineering-stack-and-repository)
13. [Testing and acceptance gates](#13-testing-and-acceptance-gates)
14. [Implementation campaign](#14-implementation-campaign)
15. [Submission and pitch](#15-submission-and-pitch)
16. [Roadmap, business and research](#16-roadmap-business-and-research)
17. [Limitations, risks and references](#17-limitations-risks-and-references)

---

## 1. Executive summary

ActuGlyph is an automated laboratory for evaluating the transition from visual perception to physical decisions. A modern vision-language model (VLM) may identify a motor, a wrench, a fastener and a bracket correctly, yet fail to determine whether the wrench can rotate or whether the motor can actually be extracted.

The system generates synthetic mechanical assemblies from a structured geometric scene, calculates reference answers using deterministic algorithms, renders visual evidence, and independently checks each task before publishing it. It then evaluates multimodal models using controlled families of related scenes. Small physical interventions may change the correct answer, whereas irrelevant appearance changes must preserve it. When a model fails, ActuGlyph can search nearby configurations, simplify the counterexample, and run controlled diagnostic probes.

The project is **not** a repair chatbot, a generic image generator, a production CAD simulator, or a robotics controller. Its primary product is trustworthy, repeatable AI evaluation infrastructure. Mechanical maintenance is the initial domain because it provides understandable visual demonstrations and testable physical constraints.

### What makes it compelling

- **Generate:** Create previously unseen mechanical reasoning problems from seeds or judge-selected parameters.
- **Verify:** Calculate reference answers without asking the evaluated model to judge itself.
- **Mutate:** Produce matched worlds with verified answer-changing and answer-preserving relationships.
- **Execute:** Validate proposed action sequences, including multiple valid solutions.
- **Investigate:** Find smaller reproducible counterexamples and measure responses to controlled evidence changes.
- **Deliver:** Export datasets, witnesses, evaluation logs, and repeatable experiments.

### What success looks like

A judge adjusts a bracket in a generated assembly. ActuGlyph recomputes the answer, validates the physical change, renders the updated image, produces a new visual task, and evaluates a model. The proof animation shows the blocked or feasible motion. The system can export the exact scene and reproduce the experiment later. No manually assigned answers or fabricated model outputs are needed.

---

## 2. Problem and opportunity

### 2.1 Recognition is not action competence

Future maintenance assistants, autonomous robots, engineering copilots and industrial systems need to answer questions such as:

- Can a tool reach this fastener from the permitted direction?
- Can the tool rotate through the required angle without interference?
- Which of several candidate paths permits component extraction?
- Which component must be moved before another component becomes accessible?
- What is the shortest valid removal sequence in a specified action space?
- Which additional view is necessary when the decisive geometry is hidden?

A plausible explanation is not evidence that a proposed action can be executed. Incorrect action judgments can matter in real-world workflows, but the hackathon prototype only evaluates simplified synthetic scenes and does not authorize real maintenance work.

### 2.2 Benchmark deficiencies addressed

| Problem | ActuGlyph response |
|---|---|
| Static datasets become familiar or limited | Seeded generation of new instances and held-out scene templates |
| Answers can be subjective | Explicit motion constraints and independent geometric checks |
| Appearance shortcuts inflate scores | Matched answer-preserving and answer-changing variants |
| Accuracy conceals instability | Pair, family, invariance and mutation metrics |
| Failures are hard to reproduce | Immutable task manifests, hashes and recorded model configuration |
| Text answers do not establish action validity | Executable, bounded action plans |
| Complex examples obscure the relevant constraint | Verified counterexample reduction |
| Some images lack decisive evidence | Visual answerability gate; separate uncertainty suite |

### 2.3 Stakeholders

Initial users are AI evaluation engineers and researchers, synthetic-data providers, and robotics model developers. Later users may include CAD companies, equipment manufacturers and industrial maintenance teams. Do not assume a buyer or partnership exists until validated.

---

## 3. Novelty and competition fit

### 3.1 Research positioning

Counterfactual testing, physical simulation, motion planning, metamorphic testing, delta debugging, and visual diagnostics are established ideas. ActuGlyph's proposed contribution is their integration into an **automated, independently checked, action-centric physical evaluation loop**. It is not defensible to claim that any one of these methods is unprecedented.

| Related work | Relevant capability | ActuGlyph's proposed emphasis |
|---|---|---|
| OmniCAD (2026) [R2] | Industrial assembly spatial reasoning and geometric feedback | Maintenance-action feasibility, controlled intervention families and failure reduction |
| DominoBench (2026) [R3] | Physical outcome prediction from still images and minimal pairs | Constrained mechanical actions, executable plans and geometric witnesses |
| Physion++ [R4] | Physical prediction and latent physical properties | Explicit mechanical constraints and repeatable action-based tests |
| ASAP [R5] | Physically informed assembly planning | Visual benchmark synthesis and model-specific diagnostic experiments |
| Delta debugging [R6] | Simplification of failure-inducing inputs | Independent verification during reduction of physical visual failures |
| Metamorphic testing [R7] | Testing expected relationships between transformed inputs | Verified relationships between visual worlds and feasible actions |

No claim of priority, patentability, or exhaustive prior-art clearance is made. The project must establish measurable value through experiments, not terminology.

### 3.2 Official judging alignment

The public Indian Innodata Frontier AI Hackathon page [R1] lists the Visual Task Factory track, build period ending December 6, 2026, and finale on December 20. Its indicative judging weights are:

| Criterion | Weight | What we must actually deliver |
|---|---:|---|
| Implementation and repeatability | 25% | Clean setup, seeded generator, reproducible tasks, real evaluation run |
| Validity and validation evidence | 25% | Independent checking, visibility controls, rejected-task records and human audit |
| Meaningful variation | 20% | Distinct reasoning mechanisms, verified mutations and held-out scene structures |
| Originality and engineering judgment | 15% | Physical mutation testing, counterexample reduction and controlled diagnosis |
| Impact and communication | 15% | Clear findings, practical domain and live experiment |

The public rubric is indicative. Private participant schema, mandatory models, quotas, file formats, eligibility and precise cutoff time must be checked before release. Build a thin organizer adapter rather than assuming this internal schema is the official schema.

### 3.3 Competitive decision

Freeze the identity as ActuGlyph. Spend the majority of implementation time on the first three judging categories (70% combined). A small trustworthy factory beats an impressive but unreliable dashboard.

Previous concept-level IB 3.0 assessment: 93/100 for the proposed complete concept (subjective, conditional on implementation). It is not a jury rating, benchmark result, or probability of winning. Actual acceptance is governed by Section 13.

---

## 4. Core scientific method

### 4.1 Physical Decision Twin Synthesis (PDTS)

Represent a world as `W = (G, P, C, A, V, Q)`, where:

- `G`: component geometry and poses;
- `P`: permitted physical properties and contact rules;
- `C`: constraints, attachment and release dependencies;
- `A`: finite action primitives and admissible paths;
- `V`: camera, projection and visual styling;
- `Q`: explicit question semantics, goal and answer contract.

Let `F(W, Q)` be the independently checked reference answer. Let `R(W, V)` be the rendered observation. A mutation `m` produces a related world `W'`. An accepted pair satisfies a declared relation, e.g. `F(W', Q) = F(W, Q)` for invariance or `F(W', Q) != F(W, Q)` for a semantic intervention.

The relationship must be verified on both instances. A mutation's intended effect is not evidence of its actual effect. A pair that does not meet its declared relation is rejected or correctly classified, never silently relabeled to fit the experiment.

### 4.2 Physics Mutation Testing

Use a typed operator registry:

| Operator | Parameters | Expected relation | Independent guard |
|---|---|---|---|
| `shift_blocker` | obstacle, displacement | flip or prescribed change | verify both motion outcomes |
| `rotate_target` | target, angle | question-dependent | validate initial state and admissible orientation |
| `change_tool` | dimensions or permitted tool | question-dependent | recalculate swept envelope |
| `add_interlock` | fastener/dependency | change valid action set | enumerate reachable bounded states |
| `recolor` | palette | preserve | geometry/state hash invariant |
| `add_distractor` | noninterfering component | preserve | check motion and visibility |
| `change_view` | allowed camera | preserve for answerable views | check projection and visibility |
| `change_evidence` | occluder or view | change information availability | verify compatible-world answers |

Avoid using color, filename, layout, arrow color, or object identity as an answer code. Randomize answer-option order deterministically and independently of the correct answer.

### 4.3 Balanced physical–visual experiment

For a binary task construct a 2×2 family:

| | Appearance A | Appearance B |
|---|---|---|
| Feasible state | A1 | B1 |
| Blocked state | A2 | B2 |

Each cell has the same question and a validated rendering. The two feasible/blocked rows must differ only by the declared physical intervention where practical. Each appearance column is independent of the correct answer. Present cells independently, in randomized order, without shared conversation context.

A constant-label baseline receives 50% binary accuracy and zero complete-family accuracy in a fully balanced family. Extend to multiclass tasks using a predeclared relationship (permutation, invariant answer, or change in valid option set), not by forcing binary labels.

### 4.4 Boundary-directed generation

For a scalar geometric parameter `x`, define signed feasibility margin `g(x)` under specified motion assumptions. For a centered straight extraction, for instance:

`g = opening_width - target_width - 2 * required_side_clearance`.

Sample verified cases on both sides of a threshold at multiple margins. For nonlinear/nonmonotonic action spaces, search candidate intervals or parameter grids, and verify each result; do not assume one unique threshold. Use a tolerance exclusion band for ambiguous or numerically unstable scenes.

### 4.5 Adaptive discovery loop

```mermaid
flowchart TD
  A[Generate structured scene] --> B[Solve and independently verify]
  B --> C[Render and verify visual evidence]
  C --> D[Publish accepted task family]
  D --> E[Evaluate model on permitted inputs]
  E --> F[Measure errors and mutation consistency]
  F --> G{Adaptive budget remains?}
  G -->|Yes| H[Select new verified nearby cases]
  H --> B
  G -->|No| I[Confirm findings on untouched seeds]
  I --> J[Export evidence and report]
```

Adaptive results cannot be merged into the fixed leaderboard as if they were an unbiased sample. Use separate discovery and confirmation datasets.

---

## 5. Task families and examples

The MVP supports planar or layered rigid components and explicitly permitted motions. All examples below are proposed, not completed benchmark items.

| ID | Family | Visual question | Answer contract | Priority |
|---|---|---|---|---|
| T1 | Tool accessibility | Can the socket reach fastener A along the indicated insertion path? | Boolean or listed accessible fastener | P0 |
| T2 | Rotational clearance | Which permitted angular sweep avoids all non-contact obstacles? | Choice or boolean for a specified sweep | P0 |
| T3 | Component extraction | Which marked direction allows the component to exit? | Choice; multiple only if contract allows | P0 |
| T4 | Repair sequence | Which proposed removal sequence reaches the goal? | Choice or executable plan | P1; first expansion |
| T5 | Minimum disassembly | What is the minimum number of non-target components to remove? | Nonnegative integer or unreachable within defined space | P1 |
| T6 | Minimum intervention | Which allowed bracket movement enables extraction at minimum cost? | Choice with unique minimum or accepted tie set | P2 |
| T7 | Evidence uncertainty | Can the decision be made from this image alone? | Feasible, blocked, insufficient evidence | P2, separate suite |
| T8 | Active viewpoint | Which permitted view resolves the uncertainty? | Choice or observation sequence | P2, separate suite |

### 5.1 World templates

- **Battery bay:** rectangular target, housing walls, removable bracket, retaining pins, candidate extraction paths.
- **Tool station:** labeled fastener pivots, socket corridors, wrench length and angular sweep obstacles.
- **Motor cradle / rail:** constrained slides, end stops, cover plates and alternative directions.
- **Serviceable assembly:** bounded removable components, accessibility and attachment constraints, goal predicate.

Use mechanically plausible layouts, orthographic views, explicit units or consistent scale, and limited material styling. Do not present generated scenes as exact industrial CAD models. Reuse the shared geometry engine; add genuine reasoning variation through changed constraints, action spaces and dependencies, not cosmetic relabeling.

### 5.2 Worked example: battery bay

A rigid 100 mm wide battery moves straight upwards, cannot rotate, and needs at least 2 mm clearance per side. The centered opening is 106 mm in world A and 102 mm in world B. The margins are +2 mm and −2 mm respectively. A and its cosmetic twin are feasible; B and its cosmetic twin are blocked under the stated rules. Actual benchmark generation should also include offset openings, nonrectangular obstacles and alternate paths so questions are not reducible to reading two numbers.

The rendered view shows the relevant geometry and movement arrow, but never the answer, margin, swept-region collision overlay or proof animation. Those appear only in the evaluator view after the model answers.

### 5.3 Worked example: wrench sweep

A rigid wrench rotates around a fixed labeled bolt. The question specifies clockwise or counterclockwise direction, starting orientation and angular range. The reference must check the entire swept shape, not merely initial and terminal positions. A blocker mutation moves an obstacle into the sweep while preserving a collision-free start. The witness identifies a collision angle or conservative certified clear interval.

### 5.4 Worked example: removal order

A fastener holds a bracket and the bracket blocks the target. A candidate sequence is checked action by action; removing an attached part before releasing its fastener fails. The planner can enumerate all supported alternatives or compute the shortest sequence in a finite state graph. If a direct path becomes feasible after one removal, a different valid path may also be accepted. Never grade exact text matching for action plans.

---

## 6. Complete feature specification

### 6.1 WorldForge — procedural world engine (P0)

Input: template ID, seed, complexity bounds, geometry ranges, allowed action types. Output: canonical scene, valid initial states, render manifest and content hash. Generate deterministic labels, unique component IDs, finite geometry and permitted contacts. Reject invalid starting intersections except explicitly modeled contacts. Use seed-separated random streams for geometry, visuals and option shuffling. Support batch generation and a judge-controlled seed.

### 6.2 BoundaryForge — feasibility-directed synthesis (P0)

Generate physical configurations near and far from known decision boundaries. Use constructive geometry for easy cases and bounded search for complex cases. Store signed margins, critical obstacle IDs and method version. Enforce a minimum visible separation and tolerance band. Record attempted/accepted counts and rejection causes.

### 6.3 TwinMatrix — mutation family construction (P0)

Build balanced factorial families and optional distractor/view/action twins. Store a transformation manifest, parent ID, expected relation and verified relation. Ensure family siblings never cross dataset splits. Support family-level reproducibility and duplicate detection.

### 6.4 EvidenceLock — visual and semantic quality gate (P0)

Validate the task renderer and question jointly. Use projected component masks, z-order/occlusion checks, minimum pixel sizes, contrast and scale constraints. Verify relevant labels, arrow direction and answer-option correspondence. Test whether the same question has different correct answers on matched images. Run text-only and swapped-image controls. A machine visibility check is necessary but not sufficient; blind human audit remains essential.

### 6.5 ActionProof — executable answer checker (P0 for core primitives; P1 for plans)

Check direct path and rotation witnesses. For optional structured plans, accept typed actions and apply them to a fresh immutable world state. Verify release preconditions, allowed motion, collision clearance and final goal. Stop at first invalid step with structured evidence. Treat unknown action IDs, malformed input, timeouts and unsupported operations separately from physical infeasibility. No arbitrary code execution from model responses.

### 6.6 ProofPack — reproducibility and evidence export (P0)

Separate public model inputs from private evaluator artifacts. Export image, question, ID and answer schema as the public record; store reference, scene parameters, witness, validator status, hashes and mutation metadata privately. Produce dataset manifests, checksums and version IDs. Support a format adapter for the organizer's actual schema. Provide `reproduce` and `verify` CLI commands.

### 6.7 Model Arena — provider-neutral evaluation (P0)

Use one model-adapter interface with vision capability checks, image transport, request limits, deterministic configuration where available, response parsing and cost logs. Record actual model ID, provider, timestamp, request hash, response and finish reason. Never invent a result or substitute a mocked response into research metrics. A mock adapter is allowed only for clearly labeled offline tests.

### 6.8 CounterForge — physical counterexample minimization (P1)

Reduce a failed scene by deleting irrelevant components, simplifying geometry or removing cosmetic complexity while preserving the task semantics, reference answer, visual answerability and observed model failure. Use a deletion-based delta debugging strategy with a capped budget. Require repeat evaluations to reduce effects of stochastic model behavior. Return the smallest counterexample found by the chosen search, not a global minimum unless exhaustively proven.

### 6.9 FaultTrace — controlled diagnostic experiments (P1)

After a failure, optionally supply a neutral crop, verified object identities, exact dimensions, relative positions or motion restrictions in separate fresh requests. Measure which intervention changes behavior. Run matched controls and new equivalent tasks. Label findings as behavioral evidence consistent with a possible failure mode, not access to the model's internal thoughts. Diagnostic inputs are not part of fixed benchmark scores.

### 6.10 FrontierMap — capability mapping (P1)

Aggregate accuracy, pair consistency, mutation score, failure types and confidence intervals by model, task family and normalized physical margin. Include sample count, coverage and abstention/error counts. Compare fixed cohorts fairly and display adaptive runs separately. Provide clickable evidence for each model failure.

### 6.11 ViewQuest — uncertainty and active observation (P2)

Construct finite compatible worlds with identical allowed observations but differing physical answers. Prove indistinguishability for exact rendered images by matching decoded pixel hashes, or clearly label approximate similarity cases. Permit an `insufficient_evidence` answer in a separate benchmark. A candidate view partitions possible worlds; choose a view or observation plan that resolves the decision at minimum cost over the defined finite set. Do not mix intentionally ambiguous items into the main solvable benchmark.

### 6.12 Optional extensions (P2 / future)

- **RealityBridge:** build an inexpensive adjustable rigid mock-up and demonstrate selected virtual predictions physically. No real industrial safety certification.
- **ToleranceTwin:** interval-valued dimensions; distinguish always feasible, always blocked and tolerance-dependent cases with certified bounds.
- **RepairOptimizer:** search a declared set of permitted design modifications and rank by explicit cost.
- **RegressionGuard:** compare model versions on a locked, documented dataset.
- **CADBridge:** import sanitized CAD geometry with supported primitives; validate units, shape and licensing before use.

---
## 7. Geometry and verification algorithms

### 7.1 Supported physical model and numerical policy

Use rigid polygons in a 2D plane, optionally with fixed height intervals for layered 2.5D interference. All coordinates are in millimeters, angles in degrees at external interfaces, and radians internally. Fixed-axis motion, bounded rotation, and finite removal transitions are the only supported primitives initially. No deformation, gravity, friction, torque, continuous free-space navigation, or force prediction is implied.

Use canonical integer or rational parameters where possible. Distinguish required engineering clearance from numerical tolerance. A collision policy defines whether touching is permitted and lists explicitly allowed contacts, such as the socket engaging a designated fastener. For other objects, reject uncertain clearance near the tolerance band. Use conservative geometric enclosures for curved paths and do not pass a result when certification cannot establish it.

### 7.2 Translation / insertion / extraction

For a moving body `B`, path `p(t) = p0 + t*d`, and stationary obstacle `O`, a collision exists if the swept volume intersects `O`, subject to contact policy. In planar pure translation the swept polygon is the Minkowski sum of `B` and the line segment `[0,d]` (with clearance inflation applied consistently). For convex polygons, the convex hull of the initial and final polygon is sufficient; nonconvex shapes require decomposition or a correct union operation.

Primary solver: construct swept polygons and check intersection with forbidden obstacles. Independent verifier: compute continuous interval overlap using separating-axis inequalities for convex polygons or independent exact-rational checks for axis-aligned rectangles, and combine over convex components. Restrict the initial release to cases both support.

Witness for feasible action: start/end pose, obstacle IDs, clearance policy and verification trace. Witness for blocked action: obstacle ID and a checked collision pose or intersection interval. A failed check on one path establishes only that path is blocked, not that no conceivable path exists.

### 7.3 Rotational clearance

A polygon rotates around pivot `c`: `B(theta) = c + Rot(theta)*(B-c)`. The complete specified angular interval is tested, not only sampled endpoints. For the MVP, restrict the wrench shape to a capsule, rectangle or union of convex pieces with an explicit bounding radius `r`.

Use adaptive interval subdivision. If angular interval width is `h` radians, every point's displacement from its midpoint pose is bounded by `2*r*sin(h/4)` for intervals no wider than a full turn; alternatively the conservative bound `r*h/2` is sufficient. If the midpoint's distance to every forbidden obstacle exceeds the displacement bound plus required clearance and tolerance, the entire interval is certified clear. A verified violating pose establishes collision. Otherwise subdivide until resolved or a configured minimum angular interval / budget is reached. Return `UNKNOWN` for unresolved intervals and reject those generated tasks.

Independent verification: use an analytically different restricted-shape checker, e.g. exact or conservatively bounded segment/circle and rectangle geometry over angular intervals. If independent continuous certification is unavailable for a geometry class, mark it unsupported and exclude it from accepted tasks. A denser sampler alone is not an independent proof of continuous clearance.

### 7.4 Finite-state disassembly

State `s = (removed_parts, released_fasteners, allowed_pose_ids)`; each action has preconditions, transition function and nonnegative cost. Build edges only after geometric and attachment validation. Use BFS for equal-cost minimum steps or Dijkstra for weighted action cost. A reachable goal has an executable witness. Exhaustive completion of a finite graph establishes unreachability within that graph; a timeout or node cap means unknown, not impossible.

Use a second verifier to replay the returned sequence without trusting the search engine's cached transitions. For optimality, independently enumerate the small bounded state space or verify a complete shortest-path certificate. Limit the initial graph to manageable part counts and predefined pose/path choices.

### 7.5 Minimum intervention

Define a finite candidate set of bracket displacements or component changes `D`, a cost function `C(delta)` and feasibility predicate. Select a candidate with minimum cost among independently verified feasible choices. Record excluded and lower-cost rejected candidates. If multiple candidates tie, accept all tied options or exclude the task from single-choice export. Do not claim global continuous optimality outside the enumerated set.

### 7.6 Visual answerability and leakage protection

Render the same canonical geometry used for checking. Use a private component-ID mask and a public RGB rendering; ensure labels are legible and match the component ID map. Define a task-specific required-evidence set (e.g. target, opening edges, movement arrow, obstructing component). Require relevant silhouettes and distinguishing pixels across semantic twins. Calibrate minimum readable geometry against image resolution using blind human tests. Appearance changes cannot obscure critical evidence.

Public questions must explicitly communicate relevant rules, including movement direction, permitted rotation, target identity and clearance when needed. Do not provide exact measurements in text if they make the image unnecessary. Where dimensions are needed, show them consistently in the image. Exclude answer-colored arrows, collision overlays, text hints, proof metadata, hidden labels, encoded seeds correlated with answers, and filename leakage. Strip image metadata before sending it to a provider.

### 7.7 Reference truth lifecycle

```text
DRAFT -> PRIMARY_SOLVED -> INDEPENDENTLY_CHECKED -> RENDERED
      -> VISUAL_GATE_PASSED -> FAMILY_GATE_PASSED -> ACCEPTED

Any failure -> REJECTED(reason, checker_version, diagnostic)
Any uncertainty or unsupported operation -> REJECTED_UNKNOWN
```

The reference solver and verifier share only documented scene semantics and input contracts, not hidden cached results or the same collision decision function. Separate code ownership and independent tests are required. Each accepted task has evidence from both. A disagreement is quarantined and investigated; no majority vote or LLM override converts a disagreement into truth.

### 7.8 CounterForge algorithm

```python
# Conceptual pseudocode; not executable implementation.
def minimize_failure(case, model, budget):
    assert repeatable_failure(case, model)
    best = case
    for candidate in bounded_delta_debug_candidates(best):
        if budget.exhausted():
            break
        if not same_question_semantics(candidate, case):
            continue
        if not independently_verified(candidate):
            continue
        if not same_reference_answer(candidate, case):
            continue
        if not visual_gate(candidate):
            continue
        if repeatable_failure(candidate, model, budget=budget):
            best = candidate
            restart_reduction_from(best)
    return best, reduction_trace, budget.consumed
```

Use explicit cost ordering (part count, obstacle count, geometry vertices, visual complexity). Require a strictly decreasing cost to avoid loops. Cache by scene + question + model + configuration hash. Stop on exhausted budget, no improving valid candidate, or cancellation. Record model variance and all rejected reductions. Revalidate final result on fresh requests; preserve the full original failure as well.

---

## 8. System architecture

```mermaid
flowchart LR
    UI[Studio / CLI] --> API[Application service]
    API --> WF[WorldForge]
    WF --> BF[BoundaryForge]
    BF --> TM[TwinMatrix]
    TM --> S[Primary solver]
    TM --> V[Independent verifier]
    S --> G[Acceptance gate]
    V --> G
    G --> R[Renderer + EvidenceLock]
    R --> P[ProofPack]
    P --> DS[(Versioned datasets)]
    DS --> E[Model Arena]
    E --> M[Metrics + FrontierMap]
    E --> C[CounterForge / FaultTrace]
    C --> TM
    M --> REP[Research report]
```

### 8.1 Architectural boundaries

| Layer | Responsibility | Must not do |
|---|---|---|
| Scene domain | Typed geometry, actions, rules and immutable state | Depend on model API or UI |
| Primary solver | Compute supported reference decisions | Trust expected mutation labels |
| Independent verifier | Independently check results/witnesses | Reuse primary decision routine |
| Rendering | Produce reproducible visual evidence and private masks | Draw hidden answers into public images |
| Acceptance | Enforce geometry, answerability and family rules | Publish unresolved tasks |
| Evaluation | Submit public inputs and capture model responses | Access private truth before inference |
| Grading | Compare parsed response or replay actions | Modify reference answer to fit model |
| Analysis | Metrics, uncertainty and diagnostics | Combine incompatible cohorts silently |
| UI/API | Orchestration and presentation | Bypass acceptance or provider security |

### 8.2 Persistence and execution

Use SQLite for metadata and file-backed immutable artifacts in an experiment directory. A content hash identifies canonical scene/question data. Each generation run records generator version, dependency versions, seed policy, platform and render settings. Each evaluation run records the dataset version, adapter, model identifier, configuration, ordering seed and responses. Use atomic writes, transactional task publication and resumable job states (`queued`, `running`, `succeeded`, `failed`, `cancelled`).

Parallelize independent generation/validation tasks using bounded workers. Serialize SQLite writes through a single writer or safe transactions. Rate-limit provider calls; honor retries and budgets. Failed external requests are visible and not silently replaced with mock data. UI uses real persisted data, not hardcoded charts.

---

## 9. Data contracts and interfaces

### 9.1 Canonical scene

Illustrative JSON, not official organizer format:

```json
{
  "schema_version": "1.0",
  "scene_id": "ag-scene-000142",
  "seed": 142,
  "template": "battery_bay",
  "units": "mm",
  "components": [
    {"id":"target", "label":"Battery", "shape":{"kind":"rect","width":100,"height":60}, "pose":{"x":150,"y":60,"angle_deg":0}, "movable":true},
    {"id":"left_wall", "label":"L", "shape":{"kind":"rect","width":50,"height":30}, "pose":{"x":74,"y":150,"angle_deg":0}, "movable":false},
    {"id":"right_wall", "label":"R", "shape":{"kind":"rect","width":50,"height":30}, "pose":{"x":226,"y":150,"angle_deg":0}, "movable":false}
  ],
  "allowed_actions": [{"id":"extract_up","type":"translate","component_id":"target","dx":0,"dy":180}],
  "constraints": {"clearance_mm":2,"rotation_allowed":false,"contact_policy":"strict_except_declared"},
  "camera": {"projection":"orthographic","pixels_per_mm":3,"width_px":1024,"height_px":1024}
}
```

The example coordinates define a 102 mm opening, hence blocked under the stated 2 mm side-clearance rule if the path crosses that opening. Actual coordinates, bounds and renderer clipping must pass validation before export.

### 9.2 Public task record

```json
{
  "task_id": "ag-000142-a",
  "image": "images/ag-000142-a.png",
  "question": "Can the battery move along the marked straight path without violating the indicated clearance?",
  "answer_type": "choice",
  "options": [{"id":"A","text":"Yes"},{"id":"B","text":"No"}]
}
```

### 9.3 Private reference and witness

```json
{
  "task_id": "ag-000142-a",
  "family_id": "ag-family-000035",
  "dataset_split": "fixed_test",
  "reference_answer": "B",
  "scene_id": "ag-scene-000142",
  "mutation": {"operator":"shift_blocker","expected_relation":"flip"},
  "validation": {"primary_status":"pending","independent_status":"pending","visual_status":"pending"},
  "witness": {"type":"blocked_translation","artifact":"witnesses/ag-000142-a.json"},
  "provenance": {"generator_version":"0.1.0","scene_sha256":null,"image_sha256":null}
}
```

`pending` and null fields deliberately indicate an illustrative, unexecuted record. Production acceptance requires real successful checks and computed hashes. Never put this record into the model prompt.

### 9.4 Structured model plan

```json
{"actions":[{"action_id":"release_A"},{"action_id":"remove_bracket_C"},{"action_id":"extract_up"}]}
```

Use a strict schema and known action IDs. Cap plan length, reject unknown fields as configured, and grade by replay and goal satisfaction. Only accept free-form plan translation if explicitly defined and evaluated separately; avoid subjective LLM-based grading for the core track.

### 9.5 Proposed API endpoints

| Method / path | Purpose |
|---|---|
| `GET /health` | Service identity, version and readiness |
| `GET /v1/templates` | Supported world templates and constraints |
| `POST /v1/scenes` | Generate a seeded scene |
| `POST /v1/scenes/{id}/mutations` | Create and check a scene transformation |
| `POST /v1/datasets` | Start validated batch generation |
| `GET /v1/jobs/{id}` | Job progress and failures |
| `POST /v1/jobs/{id}/cancel` | Cancel bounded work |
| `GET /v1/tasks/{id}/public` | Public inference record |
| `GET /v1/tasks/{id}/witness` | Evaluator-only proof artifact |
| `POST /v1/evaluations` | Start budgeted model evaluation |
| `GET /v1/evaluations/{id}/metrics` | Real evaluation metrics |
| `POST /v1/diagnostics` | Start a bounded diagnostic run |
| `GET /v1/datasets/{id}/export` | Export manifests and artifacts |

These are proposed internal endpoints, not mandatory hackathon interfaces. Keep private proof routes protected if deployed beyond localhost. Validate inputs, bound payloads, and prevent arbitrary filesystem access.

### 9.6 Proposed CLI

```bash
# Commands to implement; these are not existing commands.
python -m actuglyph generate --seed 42 --families 75 --out runs/demo
python -m actuglyph verify --dataset runs/demo
python -m actuglyph reproduce --manifest runs/demo/manifest.json --out runs/reproduction
python -m actuglyph evaluate --dataset runs/demo --adapter configured-vision-model --budget-requests 300
python -m actuglyph diagnose --evaluation runs/demo/evaluation.jsonl --max-requests 30
python -m actuglyph report --run runs/demo --out runs/demo/report.md
```

Provide `--help`, deterministic offline generation without API credentials, meaningful nonzero exit codes, and a small smoke dataset. The organizer's required command and schema take precedence once verified.

---

## 10. Benchmark and experiment design

### 10.1 Dataset composition

Recommended release target: 300–500 validated tasks, 3–4 genuinely distinct families, 50 or more blind human-audited tasks, and 2–3 actual vision models subject to access. A smaller rigorously validated dataset is acceptable if time or budget prevents these targets.

An illustrative 400-task fixed cohort comprises 100 four-member families: 30 tool-access families (120 tasks), 35 rotation families (140), 35 extraction families (140). If sequence reasoning is ready, allocate a predeclared portion to a separate fourth family; do not cherry-pick after seeing model performance. Reserve separate development, adaptive discovery and confirmation families beyond this cohort as resources allow.

Split by family and structural template, not individual images. Avoid near-duplicate layouts across held-out and development sets. Use frozen versioned manifests and a distinct generation seed namespace for confirmation. Keep adaptive cases outside the fixed cohort. Report generator acceptance/rejection counts and reasons rather than quietly hiding discarded samples.

### 10.2 Experimental protocol

| Experiment | Design | Main observation |
|---|---|---|
| E1 Fixed model comparison | Same locked tasks, prompt contract and grading for each model | Accuracy by family and overall |
| E2 Physical intervention | Matched answer-changing pairs | Correct sensitivity to physical change |
| E3 Appearance invariance | Matched answer-preserving pairs | Robustness to irrelevant styling |
| E4 Boundary response | Bins of verified physical margin, controlled visual resolution | Accuracy vs physical difficulty |
| E5 Visual necessity | Text-only, correct image, swapped image and masked critical region | Whether visual evidence matters |
| E6 Action execution | Replay model plans on finite action space | Goal success and invalid-step rate |
| E7 Adaptive discovery | Equal request budget for random and targeted sampling | Error discovery efficiency and diversity |
| E8 Counterexample reduction | Re-evaluate before/after reduction | Failure persistence and complexity reduction |
| E9 Fault localization | Matched diagnostic evidence interventions | Behavioral sensitivity to evidence |
| E10 Confirmation | Fresh seeds and held-out structures | Whether observed weakness generalizes |

E1–E5 are the primary submission experiments. E6 requires the structured action family. E7–E10 are extensions; implement only if the validation foundation works. Report missing experiments honestly.

### 10.3 Metrics

For a fixed benchmark with N tasks:

- Accuracy = number correct / N; report request/parse failure counts separately, and show accuracy among valid responses as a secondary measure.
- Answer-changing pair accuracy / Physical Mutation Score (PMS) = fraction of verified flip pairs with both answers correct. Report raw flip rate separately; flipping alone is not correctness.
- Answer-preserving pair accuracy = fraction of invariant pairs with both answers correct. Also report raw invariance rate, which can include consistently wrong predictions.
- Complete-family accuracy = number of families with all members correct / number of families.
- Balanced accuracy = mean per-class recall, when appropriate.
- Action success = plans reaching goal / all requested plans; record unsupported, malformed and physically invalid plans separately.
- Evidence benefit = paired difference in accuracy between diagnostic treatment and matched control; describe as a behavioral effect, not proof of internal cognition.
- Reduction ratio = `(original_cost - reduced_cost) / original_cost`, with defined nonzero cost and repeated failure confirmation.
- Validation acceptance rate = accepted candidates / all generated candidates; report reasons and independent disagreement rate.
- Failure discovery yield = verified, distinct failure cases per model request or per unit cost, under comparable budgets.

For uncertainty intervals, bootstrap by family rather than treating related siblings as independent. Report sample sizes and uncertainty; small subgroups are exploratory. For repeated responses, retain all samples rather than selecting the worst one. Record provider/model updates and avoid combining runs with incompatible configuration.

### 10.4 Baselines and ablations

Use majority-label and random-choice baselines, text-only inference, and a simple deterministic reference solver as a correctness check on supported inputs. The symbolic solver receives structured ground truth, so its result is not a fair visual model competitor. Compare targeted versus uniform sampling on equal compute and model-call budgets; compare with/without the physical family constraints and visual gate using rejection statistics and human audit. Never intentionally release invalid tasks as valid benchmark items.

### 10.5 Human audit protocol

Sample tasks across families, difficulty, labels and generators. Reviewers receive public images/questions only, not reference answers. Ask for an answer, confidence and reason if needed. Compare to private verified truth after responses are locked. Resolve disagreements by inspecting the evidence; ambiguous or incorrectly rendered tasks are removed with versioned change records. Record reviewer count and sample count; do not invent agreement results. Aim for at least two independent reviewers on a stratified subset if feasible. A 50-item audit is useful but does not establish perfect validity across the full dataset.

### 10.6 Model API budget and safety

For 400 tasks × 3 models × 1 pass, plan 1,200 requests before retries or diagnostics. Add only explicitly budgeted requests for repeats, text-only controls and adaptive runs. Make model count, concurrency, token cap, request timeout and spend limit configurable. Record input/output usage where available. Cache immutable requests by configuration; separate cached demo replay from live inference. Never expose API keys, private dataset truth or local paths in model prompts.

### 10.7 Results report template

| Metric | Model A | Model B | Model C |
|---|---|---|---|
| Fixed accuracy (N and interval) | TBD | TBD | TBD |
| Physical mutation pair accuracy | TBD | TBD | TBD |
| Appearance pair accuracy | TBD | TBD | TBD |
| Complete-family accuracy | TBD | TBD | TBD |
| Text-only baseline difference | TBD | TBD | TBD |
| Request and parse failure counts | TBD | TBD | TBD |
| Total requests / elapsed time / cost | TBD | TBD | TBD |

No values are measured yet. Populate only from actual logged runs. Include exact dataset manifest hash, provider/model identifiers, prompts, dates, scoring rules and limitations in the final report.

---

## 11. Application and demo experience

### 11.1 Design language

A technical research studio with neutral charcoal or light backgrounds, crisp engineering typography, accessible contrast, and blue accent for selection. Green/red are reserved for evaluator verdicts and never appear as answer signals in public tasks. Use clean orthographic diagrams and optional 3D preview of the same validated geometry. Include keyboard controls, readable labels and reduced-motion mode. The UI is not required to be a full enterprise dashboard.

### 11.2 Main screens

| Screen | Essential interactions |
|---|---|
| World Lab | Select seed/template; edit supported parameters; inspect components; preview allowed movement |
| Task Factory | Generate batch; track acceptance/rejection; preview public task; inspect verifier evidence |
| Model Arena | Select configured model, dataset and request budget; run evaluation; see actual response and grade |
| Fault Atlas | Browse failures; compare physical and appearance twins; launch bounded diagnostic/reduction |
| Dataset Hub | Search, export, validate checksums and reproduce dataset |

A judge-facing view can hide configuration complexity. Keep public task image and evaluator overlay clearly separated. Reveal the proof only after the model response. A working CLI and simple web interface are preferable to unfinished advanced screens.

### 11.3 Live demonstration script (four minutes)

| Time | Action | Message |
|---|---|---|
| 0:00–0:25 | Explain the recognition/action gap | A model may identify components yet misunderstand allowed movement. |
| 0:25–0:55 | Judge selects a fresh seed | No hand-prepared scene or manually assigned answer. |
| 0:55–1:25 | Generate and validate a task | Independent geometry checks establish the reference. |
| 1:25–1:55 | Evaluate one configured real model | Show its actual answer, or clearly label a recorded run if offline. |
| 1:55–2:25 | Reveal motion witness | Show continuous path or the verified obstruction. |
| 2:25–2:55 | Judge moves bracket, then recolors it | Physical mutation flips the answer; cosmetic mutation preserves it. |
| 2:55–3:25 | Show genuine failure/reduction if available | A simpler verified case can investigate the observed weakness. |
| 3:25–4:00 | Show fixed benchmark results and export | Reproducible evaluation data for AI developers. |

If the live model answers correctly, celebrate the valid result. Do not manipulate prompts or geometry until it fails merely to manufacture a dramatic demo. Recorded model errors must be real and clearly labeled with model/version and run ID. Prepare a verified offline generation + witness demo to survive network outages.

### 11.4 Optional physical prototype

A cardboard or acrylic enclosure, rigid block and movable bracket illustrate the same clearance threshold under fixed orientation. Use a ruler/caliper to measure physical dimensions and acknowledge manufacturing tolerance. The virtual and physical comparison is an illustration, not an industrial safety certification or substitute for the synthetic pipeline.

---

## 12. Engineering stack and repository

| Layer | Suggested choice |
|---|---|
| Language | Python 3.11+ with pinned dependencies |
| Domain / validation | Pydantic, dataclasses, standard library |
| Geometry | NumPy, Shapely; independent analytic/rational checker |
| Search / optimization | Standard-library BFS/Dijkstra, SciPy when needed; optional Z3 |
| Rendering | SVG + deterministic PNG rasterization / Pillow |
| API | FastAPI, Uvicorn |
| UI | React, TypeScript, Vite; optional Three.js |
| Persistence | SQLite, immutable JSON/PNG manifests |
| Testing | Pytest, Hypothesis, frontend component/browser smoke tests |
| Packaging | Docker / Compose, pinned lockfiles |
| Analysis | Python CSV/JSONL, optional Plotly |
| Model inference | Organizer-approved vision APIs; optional local VLM adapter |

No foundation-model training is required. Avoid new heavyweight dependencies until justified by a supported task. Local CPU development is sufficient for the initial geometry; model evaluation can use configured providers. Use licensed fonts and assets; generate original mechanical scenes rather than copying stock engineering drawings.

```text
actuglyph/
├── README.md
├── PROJECT.md
├── pyproject.toml
├── requirements.lock
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── src/actuglyph/
│   ├── domain/           # scene, action, question, witness contracts
│   ├── worlds/           # seeded templates and scene construction
│   ├── geometry/         # primary collision and feasibility checks
│   ├── verifier/         # independent checking implementation
│   ├── planner/          # finite-state search and action replay
│   ├── mutations/        # BoundaryForge and TwinMatrix
│   ├── render/           # public images and private proof overlays
│   ├── evidence/         # visibility and acceptance gates
│   ├── datasets/         # manifests, splits, export and reproduction
│   ├── evaluation/       # provider adapters, parsing and budget control
│   ├── diagnostics/      # CounterForge and FaultTrace
│   ├── metrics/          # fixed/adaptive analysis
│   ├── api/              # service endpoints
│   └── cli.py
├── web/                  # research studio
├── tests/
│   ├── unit/
│   ├── property/
│   ├── independent/
│   ├── integration/
│   └── fixtures/
├── configs/              # validated generation / evaluation presets
├── examples/             # small public smoke dataset
├── docs/                 # methodology, limitations, demo, organizer mapping
└── runs/                 # ignored by default; selected artifacts packaged
```

### Security and engineering rules

Keep keys in environment variables or approved secret stores, never commit them. Start offline without keys and display model evaluation as unconfigured. Pin dependencies; run dependency and secret checks before release. Bind local services safely, validate filenames and IDs, and use dedicated artifact roots. Do not execute model-supplied source code. Apply quotas to generation size, geometry complexity, plan length, storage and inference. Make long-running work cancellable. Do not claim Docker reproducibility until tested in a clean environment.

---

## 13. Testing and acceptance gates

### 13.1 Required test categories

| Test category | Examples |
|---|---|
| Geometry fixtures | Clear/blocked translation, endpoint-clear but intermediate-blocked rotation, touching policy, offset target |
| Independent verification | Different solver agrees on known fixtures and randomized accepted cases; injected disagreement rejects |
| Numerical robustness | Near-boundary unknowns, extreme units, degenerate shapes, invalid polygons, tolerance consistency |
| State/action rules | Attached component cannot move; correct release; invalid sequence rejected; alternative valid plans accepted |
| Mutation correctness | Both directions of flip, cosmetic invariance, distractor interference detection |
| Rendering | Correct scale, labels, camera mapping, no answer overlays, critical-region visibility |
| Leakage | Text-only baseline, neutral filenames, image metadata stripped, public/private separation |
| Reproducibility | Same seed and pinned version produce identical scene/question; image hashes verified where renderer is deterministic |
| Dataset integrity | No family split leakage, duplicate detection, unique IDs, valid options, manifest checksums |
| Model adapters | Malformed output, timeout, quota, cancellation, missing keys, truthful offline mode |
| Diagnostics | Reduction terminates, reference preserved, failure repeats, budget enforced |
| UI / end-to-end | Fresh seed to accepted task, real evidence reveal, export, clean Docker smoke |

### 13.2 Explicit release gates

- [ ] G0 — Obtain organizer requirements and document the adapter mapping; mark any inaccessible requirement.
- [ ] G1 — Three different task families run end to end from fresh seeds; no hand-assigned answers.
- [ ] G2 — Every accepted task has a successful independent checker result; disagreement and unknown paths demonstrably rejected.
- [ ] G3 — Verified answer-changing and answer-preserving family pairs; question and renderer agree; no obvious answer leakage.
- [ ] G4 — Locked dataset manifest and reproducibility check; no family overlaps between splits.
- [ ] G5 — Actual organizer-compatible model evaluation completed if access is available; record model IDs and all failures. If unavailable, explicitly report incomplete evaluation, never substitute mock scores.
- [ ] G6 — Stratified blind human audit completed; ambiguous tasks removed with provenance.
- [ ] G7 — Fresh install / Docker smoke test and README instructions validated on a clean environment.
- [ ] G8 — Actual metrics, limitations, demo assets and submission package inspected independently.
- [ ] G9 — P1 only: at least one real controlled diagnostic or minimized counterexample, or clear evidence that no failure was observed in the tested cases.

### 13.3 Exit criteria and fallback

A release must not claim that an uncertified geometry class is supported. If rotation checking is not ready, replace that family with another genuinely distinct verified reasoning family rather than weakening the proof policy. If structured plan evaluation is unfinished, export only permitted static questions. If provider access is blocked, ship the validated factory and truthful offline demonstration while acknowledging the missing official evaluation requirement. Do not equate a passing mock harness with completion of the full challenge.

---

## 14. Implementation campaign

### 14.1 Schedule (IST planning dates)

Public event build period ends December 6, 2026. The exact submission cutoff must be checked privately. Plan to finish by December 5 and reserve December 6 for packaging only.

| Date | Campaign | Exit condition |
|---|---|---|
| Dec 2 | Core vertical slice | Generate one world, compute primary/independent answer, render and export; extend to verified translation tasks |
| Dec 3 | Full factory | Three verified task families, mutation matrix, visual gate, batch generation and fixed manifest |
| Dec 4 | Evaluation | Real adapter, locked cohort, baseline and counterfactual experiments, actual results |
| Dec 5 | Differentiation and release | CounterForge/FaultTrace if core is stable; human audit, clean install, final demo and report |
| Dec 6 | Submission | Re-run targeted smoke checks, verify checksums and submit before official cutoff |

### 14.2 Parallel implementation ownership

If using a coding agent with actual team/subagent orchestration, launch independent workers concurrently before waiting. Otherwise use real human parallelism or honestly disclose sequential work. Do not label a single sequential agent as multiple workers.

| Worker | Exclusive ownership | Deliverable |
|---|---|---|
| Lead integrator | Contracts, orchestration, integration and release | Frozen schemas, acceptance dashboard, merge and release evidence |
| Geometry worker | `geometry/`, primary solver tests | Supported continuous motion primitives and witnesses |
| Verification worker | `verifier/`, independent tests | Independent decisions and adversarial fixtures, no reuse of primary solver |
| Generation worker | `worlds/`, `mutations/` | Deterministic templates and validated twin families |
| Rendering/data worker | `render/`, `evidence/`, `datasets/` | Readable public task images, masks, export and split integrity |
| Evaluation worker | `evaluation/`, `metrics/`, `diagnostics/` | Real model adapter, experiment controls, budgeted diagnostics |
| UI/demo worker | `web/`, demo documentation | Working studio connected to actual API, accessible interaction |
| Independent reviewer | Read-only review until ownership assigned | Clean setup, evidence checks, leakage and release audit |

Use separate worktrees or mutually exclusive paths. Freeze shared contracts early; changes require integrator review. Dispatch dependency-ready work without blocking unrelated tracks. Each worker reports commit ID, commands, test evidence, blockers and artifact paths. Record worker identities and overlapping timestamps if claiming concurrent execution. Avoid repeating expensive tests without a changed dependency; still run final integrated acceptance once.

### 14.3 Critical path

1. Scene/action/answer contracts.
2. One independently verifiable motion family.
3. Rendered public task and private witness separation.
4. Mutation and acceptance pipeline.
5. Additional distinct task families.
6. Locked dataset and model evaluation.
7. Counterexample reduction and diagnostic extensions.
8. Independent release review and submission.

### 14.4 Anti-scope-creep rules

P0: everything required for generation, truth, rendering, variation, reproducibility and model evaluation. P1: finite plans, reduction, diagnostics and capability maps. P2: active views, real prototype, CAD import, advanced optimization. No new feature may displace a failing P0 gate. Do not spend the remaining build days training a model, designing elaborate authentication, adding generic chatbots, or building industrial-grade simulation.

---

## 15. Submission and pitch

### 15.1 Deliverables checklist

Confirm all mandatory portal requirements and adapt the following recommended package:

- Source repository with reproducible setup, lockfiles and license notices.
- One-command generation/verification smoke workflow and optional web UI.
- Public tasks and separately stored reference answers/witnesses.
- Dataset manifest, seeds, schema, split policy, acceptance/rejection logs and checksums.
- Real model evaluation logs, fixed metrics, control experiments and failure evidence.
- Methodology/report, independent validation explanation, human audit summary and limitations.
- Demo video or live walkthrough as required, and submission form information.
- Organizer schema adapter and mandatory provider/configuration mapping.
- No secrets, fabricated results, unauthorized assets or unsupported claims.

### 15.2 Project description (submission draft)

ActuGlyph is a visual-to-action intelligence evaluation engine designed to measure whether multimodal AI models understand what is physically possible, rather than merely recognize objects. It automatically generates synthetic mechanical environments, creates visual reasoning tasks, independently computes and checks reference answers, and evaluates models under controlled physical and visual transformations.

Its Physical Decision Twin Synthesis method creates related worlds in which relevant geometric changes alter action feasibility while irrelevant appearance changes preserve the correct answer. Physics Mutation Testing, executable motion witnesses and automated counterexample minimization enable researchers to investigate observed model weaknesses with reproducible physical experiments.

ActuGlyph initially focuses on tool accessibility, rotational clearance, component extraction and constrained disassembly. Its modular task factory can support future AI evaluation in robotics, industrial automation, engineering design and maintenance. The submission emphasizes repeatability, answer validity, meaningful variation and actual model evaluation rather than unverified industrial capability.

### 15.3 45-second pitch

"AI can identify a wrench, a motor and a battery. But can it tell whether the wrench can turn, or whether the battery can actually be removed? ActuGlyph tests the difference between seeing and understanding. Our engine generates new mechanical worlds, mathematically verifies their answers and changes physical constraints to test whether an AI model updates its decisions correctly. It can also investigate observed failures by reducing them into smaller, reproducible examples. Instead of another static benchmark or chatbot, we are building a repeatable physical intelligence laboratory for frontier AI. See. Reason. Act. Prove."

### 15.4 Questions judges may ask

| Question | Defensible response |
|---|---|
| Why not ask an LLM to generate the answer? | The evaluated model is not a source of truth; independent geometry checks and explicit action constraints establish references. |
| How is this different from existing physical benchmarks? | Focus on maintenance-action feasibility, verified mutation families and automated reduction/diagnostics in one reusable factory. Compare against related work without claiming absolute novelty. |
| Is it really visual? | Matched scenes share questions but differ in geometry; evaluate text-only, swapped-image and masked-region controls, plus human review. |
| What if both solvers share a bug? | Different algorithms, analytic fixtures, independent tests and human audits reduce shared error risk; no perfect validity claim. |
| Can it verify any robot motion? | No. Only specified rigid-body primitives and bounded action spaces are supported. |
| What if the model gets everything right? | That is a valid finding. Report measured performance and explore harder verified cases without fabricating errors. |
| How do you know why a model failed? | Controlled probes reveal behavioral patterns, not direct access to the internal reasoning process. |
| Can you reproduce it? | Supply pinned generator, scene seeds, manifests, solver versions and exact evaluation configurations. |
| Is this patentable? | The combination warrants further investigation, but no patentability or novelty clearance has been completed. |

---

## 16. Roadmap, business and research

### 16.1 Product roadmap

| Stage | Focus | Gate before expansion |
|---|---|---|
| Hackathon MVP | Mechanical visual task factory | Validated reproducible benchmark and actual evaluation |
| Research release | Larger geometry families, improved fault localization | Independent replication and robust held-out results |
| Evaluation SDK | Integration with CI and model release workflows | Stable versioned API, reproducibility and licensing |
| Synthetic data platform | Export verified training/evaluation samples | Leakage controls, data quality and user demand |
| Robotics evaluation | Richer 3D motion and executable plans | Physics validation, domain experts and safety evaluation |
| Repairability design | CAD integrations and permitted design interventions | CAD interoperability and real engineering validation |
| Physical AI lab | Active perception, uncertainty, cross-domain worlds | Reliable benchmarks outside mechanical toy scenes |

### 16.2 Commercial hypotheses

The first product is evaluation infrastructure, not a consumer repair service. Potential models include licensed benchmark packs, evaluation-as-a-service, private synthetic task factories and enterprise regression testing. Validate demand with AI evaluation teams, synthetic data companies and robotics developers. No revenue, market size, customer commitment or patent status has been established.

### 16.3 Research direction

Proposed paper title: **ActuGlyph: Executable Counterfactuals and Automated Fault Localization for Visual Physical Reasoning in Frontier AI Models.**

Research questions:

- Do frontier VLMs respond to physically meaningful changes while remaining invariant to appearance changes?
- Do physical feasibility margins predict model error after accounting for visual resolution and scene complexity?
- Does targeted generation find more distinct verified failures per request than random generation?
- Can reduction preserve observed failures while substantially simplifying scene complexity?
- Which controlled evidence interventions improve performance, and do the findings generalize to unseen scene families?

A publishable paper requires stronger related-work review, public methodology, adequate sample size, statistically defensible experiments, reproducible data and limitations. A patent filing would require independent legal and prior-art assessment. The name ActuGlyph is a working identity; trademark and domain clearance remain necessary.

---

## 17. Limitations, risks and references

### 17.1 Risk register

| Risk | Severity | Mitigation |
|---|---|---|
| Both solvers agree on incorrect truth | High | Independent algorithms, exact fixtures, property tests, human review |
| Image cannot support the answer | High | EvidenceLock, resolution/occlusion checks, blind audit |
| Sparse rotation checks miss collisions | High | Continuous conservative certification; reject unresolved cases |
| Artificial task shortcuts | High | Balanced twins, neutral render, text-only/swapped-image baselines |
| Overlap with prior work | High | Focus on combined action-centric verification, reduction and controlled experiments; honest citations |
| API unavailable or expensive | High | Organizer adapter, configurable limits, real recorded replay, offline factory; disclose missing evaluation |
| Scope exceeds deadline | High | Three verified families before optional extensions; strict release gates |
| Adaptive evaluation biases leaderboard | High | Separate locked, discovery and confirmation cohorts |
| Stochastic model failures disappear | Medium | Repeat requests and report uncertainty, do not cherry-pick |
| Diagnostic inference overstates cognition | Medium | Describe behavior and controls, not internal model states |
| Prototype mistaken for industrial guidance | High | Explicit restricted assumptions, no real-world safety claims |
| Private organizer requirements differ | High | Verify participant portal before final packaging; maintain adapter layer |

### 17.2 Evidence status

This file is a design specification based on the approved ActuGlyph concept and the earlier KineMend proposal. It does not report completed code, measured performance, confirmed benchmark size, user studies, patents, or industrial validation. All sample scenes, interfaces, API commands, metrics targets and architecture choices are proposals. The public event schedule and related research were checked during preparation; private participant instructions, exact submission cutoff and mandatory model configuration remain unavailable. The public rubric weights are indicative. No project can be guaranteed to win.

### 17.3 References and verification links

- **[R1]** Innodata Frontier AI Hackathon 2026, Hack2skill public event page: https://hack2skill.com/event/innodata — track, indicative rubric and public build/finale timeline (checked December 2, 2026).
- **[R2]** *OmniCAD: A Large-Scale Benchmark for 3D Spatial Reasoning in Robotics Assemblies*, arXiv:2608.22637 — https://arxiv.org/abs/2608.22637 (checked December 2, 2026).
- **[R3]** *DominoBench: Evaluating Multi-Step Physical Reasoning from Still Images*, arXiv:2611.20385 — https://arxiv.org/abs/2611.20385 (checked December 2, 2026).
- **[R4]** Physion++ research paper, NeurIPS 2023 proceedings — https://proceedings.neurips.cc/paper_files/paper/2023/file/d3e8011c912e651ab2a76e7935a1e464-Paper-Datasets_and_Benchmarks.pdf (related-work pointer; full paper not reviewed for this blueprint).
- **[R5]** ASAP, assembly planning project — https://asap.csail.mit.edu/ (related-work pointer from original project proposal; not reverified here).
- **[R6]** Andreas Zeller and Ralf Hildebrandt, *Simplifying and Isolating Failure-Inducing Input*, IEEE Transactions on Software Engineering, 2002 (foundational delta-debugging reference; bibliographic pointer).
- **[R7]** Metamorphic testing, established software testing methodology (research direction to include in the extended literature review).

---

## Final product definition

**ActuGlyph = verified physical world generation + controlled mutation testing + independent reference checking + real model evaluation + reproducible failure investigation.**

The project wins credibility by demonstrating a new, previously unseen physical task, proving its answer, testing the model and documenting the result. The strongest submission is not the one with the most modules: it is the one with the most convincing working evidence.

**See. Reason. Act. Prove.**
