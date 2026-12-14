# VAVETEK Autonomous 3D Navigation Agent

Navigation planning for axis-aligned 3D scenes. The Python service interprets natural language with an OpenAI-compatible tool-calling model, then generates, validates and ranks candidate paths with deterministic geometry code. The supplied three cases are fixtures, not planner-specific route coordinates.

## Features

- Whole-segment checks for obstacle clearance, operating bounds, altitude and route length.
- Multiple dynamically constructed lateral and vertical detours; sampled diversity checks; deterministic preference ranking.
- A bounded agent tool-selection loop, JSONL event logging, JSON session persistence and schema-checked result objects.
- FastAPI service and responsive Next.js dashboard with a live Three.js scene, route selection and result download.
- Groq, OpenAI-compatible and Ollama provider configuration; offline `AgentClient(stub=True)` for tests.

## Stack

Python 3.11+, FastAPI, Pydantic, NumPy, jsonschema, python-dotenv, OpenAI SDK, pytest, Uvicorn; Next.js 14, React, TypeScript, Tailwind, React Three Fiber, Drei and Lucide.

## Architecture

```mermaid
flowchart LR
  UI[Next.js dashboard] --> API[FastAPI]
  CLI[run.py] --> ORCH[Agent orchestrator]
  API --> ORCH
  ORCH --> LLM[OpenAI-compatible tool selector]
  ORCH --> GEN[Candidate generator]
  GEN --> GEO[Segment geometry and route validator]
  GEO --> DIV[Sampled diversity and metrics]
  DIV --> RANK[Deterministic ranking]
  RANK --> SCHEMA[JSON Schema validation]
  ORCH --> SESSION[JSON session and JSONL log]
```

## Layout

```text
backend/          API, agent adapter, orchestration, geometry, route generation, tools
datasets/         Original case_a/b/c scene files
examples/         Original sample output
schema/           Original authoritative result schema
tests/            Offline and API tests
frontend/         Next.js dashboard
results/          CLI and API outputs
logs/             JSON Lines agent events
VAVETEK_Applicant_Assignment.pdf  Original assessment reference
```

## Install

From the project directory:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd frontend
npm install
```

Copy `.env.example` to `.env` for local development. Never add a populated `.env` to a submission archive.

### LLM configuration

For Groq, set `LLM_PROVIDER=groq`, `GROQ_API_KEY`, and `LLM_MODEL`. `LLM_BASE_URL` defaults to `https://api.groq.com/openai/v1`. The key remains on the backend. For a compatible endpoint use `LLM_PROVIDER=openai`, `LLM_BASE_URL`, `LLM_MODEL`, and `OPENAI_API_KEY`. For Ollama set `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, and a locally available `LLM_MODEL`.

Set `LLM_PROVIDER=stub` for offline API tests. The test suite itself constructs the stub directly and does not need a provider key.

## CLI

From the project directory:

```bash
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/result_A.json --stub-llm
python run.py --scene datasets/case_b.json --request "Use case B obstacles and limit altitude to 4 m." --out results/result_B.json --session sessions/public.json --stub-llm
python run.py --scene datasets/case_a.json --request "Now find the route with the greatest clearance among the feasible routes." --out results/result_B_clearance.json --session sessions/public.json --stub-llm
python run.py --scene datasets/case_c.json --request "Find a route." --out results/result_C.json --stub-llm
```

The original assignment uses the same Case A then Case B session sequence; the session file retains prior constraints. Each output is validated against `schema/result.schema.json`; exit code 0 means a result file was written, including an `error` or infeasibility result.

## Backend

```bash
uvicorn backend.api:app --reload --host 127.0.0.1 --port 8000
```

The health endpoint is `GET /health`. Configure `ALLOWED_ORIGINS` as a comma-separated origin list. Render uses `render.yaml` and starts `uvicorn backend.api:app --host 0.0.0.0 --port $PORT`.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` to the backend origin (for local work, `http://localhost:8000`). On Vercel, set the same variable to the deployed Render service URL. Deploy the `frontend/` directory as the Vercel root.

## Tests

```bash
python -m pytest -q tests
```

Tests use deterministic scenes and an offline stub, including geometry, validation, diversity, session updates, schema checks and FastAPI requests. No live LLM key is required.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Service/provider status |
| GET | `/api/scenes` | List supplied scenes |
| GET | `/api/scenes/{scene_id}` | Read a named scene |
| POST | `/api/navigate` | Plan routes and return result/metrics/session IDs |
| POST | `/api/session` | Create a server-owned session |
| GET | `/api/session/{session_id}` | Read session state |
| DELETE | `/api/session/{session_id}` | Delete a session |
| GET | `/api/results/{result_id}` | Read a saved result |

Navigation request JSON: `{"scene_id":"A","request":"Find three routes and recommend the shortest.","session_id":null}`. The API resolves only the named built-in scenes and UUID-based session/result IDs; it accepts no file paths.

## Geometry and ranking assumptions

All coordinates use metres. A route is piecewise linear. Segment-to-box distance is the minimum of a convex piecewise quadratic distance function, evaluated at interval endpoints and the stationary point in each interval. The validator uses 1e-6 m tolerance and inclusive bounds, altitude, distance, and clearance. Route length is the sum of segment lengths. Diversity samples each route at 0.02 m spacing and checks separation in both directions using the assessment's 1.5 m rule. The route generator proposes lateral corridors and an over-obstacle corridor based on current obstacle extents and constraints; exact validation decides whether to retain them. It is a bounded heuristic candidate generator rather than a complete search of continuous configuration space, so a search that cannot prove infeasibility reports `not_found`.

The proof check recognizes an axis-aligned obstacle spanning the full cross-section between the endpoints. It does not claim proof for all possible infeasible arrangements. For a scene with no obstacles, the schema-compatible minimum-clearance convention is 0.000 m because the infimum over an empty obstacle set is not a finite JSON number.

## Limitations

Candidate generation uses a small family of axis-aligned corridors and can miss valid routes in complex scenes. The frontend activity pane is intentionally compact. Session files are local JSON and are not shared across Render instances; a persistent volume or database is needed for horizontally scaled deployment. Live provider availability depends on the configured endpoint and model.
