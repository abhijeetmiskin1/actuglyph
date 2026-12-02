# Official Organizer Requirements Mapping

**Competition:** Innodata Frontier AI Hackathon 2026 — Visual Task Factory  
**Public Source Checked:** [Innodata AI Hackathon | Hack2skill](https://hack2skill.com/event/innodata) and [Innodata Frontier AI Hackathon 2026 — HireToday](https://www.hiretoday.in/competitiondetails/40000278) (checked 2026-12-02)

## Confirmed Public Information
- **Tracks:** Coding Task Factory, Visual Task Factory (ActuGlyph targets **Visual Task Factory**).
- **Timeline:** Build period ends **December 6, 2026**; Grand Finale in New Delhi (event ends December 20, 2026).
- **Indicative Judging Weights:**
  - Implementation and repeatability: 25%
  - Validity and validation evidence: 25%
  - Meaningful variation: 20%
  - Originality and engineering judgment: 15%
  - Practical impact and communication: 15%
- **Allowed Tools (public listing):** Any programming language, provided model APIs, coding assistants.

## Unavailable Private Portal Requirements (Blocker Logged)
The following items require authenticated access to the private participant portal and were not present locally in `/Users/abhijeetmiskin/AppData/Hack2s`:
- Exact official submission JSONL/JSON task schema
- Mandatory organizer-provided model endpoints and API credentials
- Official API credit/rate limits
- Mandatory minimum/maximum dataset size
- Exact submission cutoff timestamp and timezone on December 6, 2026
- Official demo video/live duration constraints

## Mitigation
ActuGlyph implements a configurable organizer export adapter (`src/actuglyph/datasets/organizer_adapter.py`) and provider-neutral model adapters (`src/actuglyph/evaluation/`) so private schema and model credentials can be plugged in without refactoring the core factory.
