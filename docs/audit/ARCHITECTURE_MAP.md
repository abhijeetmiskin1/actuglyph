# Architecture Map: ActuGlyph + Harbor Coding Task Factory

```
ActuGlyph (v3.3.0 — Dual-Track: Physical Intelligence Lab + Harbor Coding Task Factory)
├── baselines/
│   ├── click/                      # Upstream pallets/click v8.5.1 (gitignored, intact history)
│   └── click_provenance.json       # Machine-readable upstream provenance & BSD-3-Clause record
├── src/actuglyph/
│   ├── task_factory/               # NEW: Harbor v0.25.0 Coding Task Factory
│   │   ├── models.py               # Pydantic schemas (Provenance, Candidate, TaskSpec, ValidationReport, ExecutionResult)
│   │   ├── repository_analyzer.py  # AST + Git analyzer over real Click source files
│   │   ├── candidate_discovery.py  # Feature-slot discovery & 5-task catalog grounded in Click 8.5.1
│   │   ├── spec_generator.py       # Generates unambiguous instruction.md, tests, and oracle patch
│   │   ├── harbor_builder.py       # Packages Harbor v0.25.0 directory (task.toml, Dockerfile, test.sh, solve.sh)
│   │   ├── validator.py            # Strict structural, schema, security, and static-quality gate
│   │   ├── executor.py             # Isolated git-worktree local verifier (nop/oracle/negative) + Harbor Docker runner
│   │   ├── registry.py             # Persistent JSON registry + ZIP export
│   │   └── orchestrator.py         # End-to-end factory pipeline controller
│   ├── api/
│   │   ├── app.py                  # FastAPI entrypoint (mounts factory_router alongside studio & twin routers)
│   │   └── factory_routes.py       # NEW: /v1/factory/* REST endpoints
│   ├── cli.py                      # Extended with `actuglyph factory ...` subcommands
│   └── [existing v3.2.0 modules]   # Preserved intact
├── harbor_tasks/                   # Generated Harbor v0.25.0 task packages (5 distinct Click feature tasks)
│   ├── click-choice-aliases/
│   ├── click-group-aliases/
│   ├── click-option-mutual-exclusion/
│   ├── click-formatter-table/
│   └── click-testing-result-helpers/
├── web/
│   ├── index.html                  # Extended with Coding Task Factory tab
│   └── js/factory.js               # Interactive Factory UI (Repository, Generate, Library, Details, Validate, Execute, Export)
└── tests/
    └── test_task_factory.py        # End-to-end unit, API, schema, and execution tests
```
