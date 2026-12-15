# VAVETEK Autonomous 3D Navigation Agent

Navigation planning for axis-aligned 3D scenes. The Python service interprets natural-language requests with an OpenAI-compatible tool-calling model, then generates, validates and ranks candidate paths using deterministic geometry code. The supplied three cases are test fixtures, not planner-specific route coordinates.

## Live deployment

- **Frontend:** https://autonomous-3-d-navigation.vercel.app
- **Backend:** https://autonomous-3d-navigation.onrender.com
- **Health check:** https://autonomous-3d-navigation.onrender.com/health

The application is deployed and working successfully. The frontend communicates with the backend, and live navigation requests using Groq have been tested successfully.

The backend runs on Render and may take a little longer to respond to the first request after a period of inactivity.

Detailed reports and guides are available in `documentation/`.

## Features

- Whole-segment checks for obstacle clearance, operating bounds, altitude and route length.
- Multiple dynamically constructed lateral and vertical detours, sampled route-diversity checks and deterministic preference ranking.
- A bounded agent tool-selection loop, JSONL event logging, JSON session persistence and schema-checked result objects.
- FastAPI service and responsive Next.js dashboard with an interactive Three.js scene, route selection and result download.
- Groq, OpenAI-compatible and Ollama provider configuration.
- Offline `AgentClient(stub=True)` support for reproducible tests without an API key.

## Technology stack

**Backend:** Python 3.11+, FastAPI, Pydantic, NumPy, jsonschema, python-dotenv, OpenAI SDK, pytest and Uvicorn.

**Frontend:** Next.js 15 (Pages Router), React, TypeScript, Tailwind CSS, React Three Fiber, Drei and Lucide.

**Deployment:** Vercel for the frontend and Render for the backend.

## Architecture

```text
Next.js dashboard
       |
       v
    FastAPI
       |
       v
 Agent orchestrator
       |
       +---- OpenAI-compatible tool selector
       |
       +---- Candidate generator
       |
       +---- Segment geometry and route validator
       |
       +---- Sampled diversity and route metrics
       |
       +---- Deterministic ranking
       |
       +---- JSON Schema validation
       |
       +---- JSON session persistence and JSONL logging

CLI (run.py) ----------------> Agent orchestrator
```

The CLI and API share the same orchestration and planning logic. The LLM selects tools, while deterministic code handles candidate generation, geometry, validation, metrics and ranking.

## Repository layout

```text
backend/          API, agent adapter, orchestration, geometry, route generation, tools
datasets/         Original case_a/b/c scene files
examples/         Original sample output
schema/           Original authoritative result schema
tests/            Offline and API tests
frontend/         Next.js dashboard (src/pages; shared components in src/app)
documentation/    Reports and guides
results/          CLI and API outputs (generated locally, git-ignored)
logs/             JSON Lines agent events (git-ignored)
VAVETEK_Applicant_Assignment.pdf
                  Original assessment reference
```

## Installation

Clone the repository:

```bash
git clone https://github.com/Omanshu09/Autonomous-3D-Navigation.git
cd Autonomous-3D-Navigation
```

Create and activate a Python virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Install the frontend dependencies:

```bash
cd frontend
npm ci
cd ..
```

Copy `.env.example` to `.env` for local development. The application code does not load this file automatically. Start the backend with Uvicorn's `--env-file` option or export the variables in your shell.

Never commit a populated `.env` file or include API keys in a submission archive.

## LLM configuration

### Groq

Set the following environment variables:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
LLM_MODEL=your_tool_calling_model
```

`LLM_BASE_URL` defaults to:

```text
https://api.groq.com/openai/v1
```

The API key stays on the backend and must never be exposed through a frontend environment variable.

### Other OpenAI-compatible providers

For another compatible endpoint, configure:

```env
LLM_PROVIDER=openai
LLM_BASE_URL=your_provider_base_url
LLM_MODEL=your_model_name
OPENAI_API_KEY=your_api_key
```

### Ollama

For a local Ollama installation, configure:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=your_local_model
```

### Offline stub

Set:

```env
LLM_PROVIDER=stub
```

The test suite constructs its own offline stub and does not require a provider API key.

## Running the CLI

Run these commands from the project root.

The first command plans routes for Case A:

```bash
python run.py --scene datasets/case_b.json --request "Find three routes and recommend the shortest." --out results/result_A.json --session sessions/public.json --stub-llm
```

The second command updates the same session with Case B constraints:

```bash
python run.py --scene datasets/case_b.json --request "Use case B obstacles and limit altitude to 4 m." --out results/result_B.json --session sessions/public.json --stub-llm
```

The third command requests the route with the greatest clearance:

```bash
python run.py --scene datasets/case_a.json --request "Now find the route with the greatest clearance among the feasible routes." --out results/result_B_clearance.json --session sessions/public.json --stub-llm
```

The fourth command checks Case C:

```bash
python run.py --scene datasets/case_c.json --request "Find a route." --out results/result_C.json --stub-llm
```

The original assignment uses the same Case A followed by Case B session sequence. The session file retains previous constraints across follow-up requests.

Each output is validated against `schema/result.schema.json`. Exit code `0` means a result file was written. The result can still contain an `error` or infeasibility status.

## Running the backend

From the project root:

```bash
uvicorn backend.api:app --env-file .env --reload --host 127.0.0.1 --port 8000
```

The health endpoint is:

```text
http://localhost:8000/health
```

Configure `ALLOWED_ORIGINS` as a comma-separated list of permitted frontend origins.

The Render deployment uses `render.yaml` and starts the service with:

```bash
uvicorn backend.api:app --host 0.0.0.0 --port $PORT
```

## Running the frontend

From the project root:

```bash
cd frontend
npm ci
npm run dev
```

Open:

```text
http://localhost:3000
```

For local development, the frontend uses `http://localhost:8000` as its default backend address. Set `NEXT_PUBLIC_API_BASE_URL` to change the backend origin.

On Vercel, deploy the `frontend/` directory as the project root and configure `NEXT_PUBLIC_API_BASE_URL` with the deployed backend address. This variable is read at build time, so redeploy after changing it.

## Running tests

From the project root:

```bash
python -m pytest -q tests
```

The automated tests use deterministic scenes and an offline stub. They cover geometry, route validation, diversity, session updates, schema checks and FastAPI requests.

No live LLM API key is required to run the test suite.

After running the four CLI commands above, independently verify the saved scenario results:

```bash
python tests/verify_scenarios.py
```

The verification script expects the generated result files to exist first.

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service and provider status |
| GET | `/api/scenes` | List supplied scenes |
| GET | `/api/scenes/{scene_id}` | Read a named scene |
| POST | `/api/navigate` | Plan routes and return results, metrics and session IDs |
| POST | `/api/session` | Create a server-owned session |
| GET | `/api/session/{session_id}` | Read session state |
| DELETE | `/api/session/{session_id}` | Delete a session |
| GET | `/api/results/{result_id}` | Read a saved result |

Example navigation request:

```json
{
  "scene_id": "A",
  "request": "Find three routes and recommend the shortest.",
  "session_id": null
}
```

The API resolves only the named built-in scenes and UUID-based session and result IDs. It does not accept arbitrary file paths.

## Geometry and ranking assumptions

All coordinates use metres. A route is piecewise linear.

Segment-to-box distance is calculated using a convex piecewise quadratic distance function. The segment is divided into intervals at box face-plane crossings. The minimum is evaluated at interval endpoints and stationary points.

The validator uses a tolerance of `1e-6` metres. Bounds, altitude, distance and clearance checks are inclusive.

Route length is the sum of its segment lengths.

Route diversity samples each route at `0.02` metre spacing and checks separation in both directions using the assessment's `1.5` metre rule.

The route generator proposes lateral corridors and an over-obstacle corridor based on current obstacle extents and constraints. Exact geometric validation decides whether a candidate is retained.

Candidate generation is a bounded heuristic, not a complete search of continuous configuration space. If the search cannot find a route and cannot prove infeasibility, the result reports `not_found` rather than claiming that no route exists.

### Infeasibility proof

The proof check recognizes an axis-aligned obstacle spanning the full cross-section between the start and goal. It does not claim to prove infeasibility for every possible obstacle arrangement.

For a scene with no obstacles, the schema-compatible minimum-clearance convention is `0.000` metres because the infimum over an empty obstacle set is not a finite JSON number.

## Limitations

Candidate generation uses a bounded family of axis-aligned corridors and can miss valid routes in complex scenes.

The frontend activity pane is intentionally compact.

Session files are stored as local JSON and are not shared across Render instances. A persistent volume or database is needed for horizontally scaled deployment.

Infeasibility is proven only for a single wall-like box spanning the full cross-section between the endpoints.

The API has no authentication or rate limiting.

Live provider availability depends on the configured endpoint and model.

## Documentation

The `documentation/` directory contains the detailed project reports and guides:

- Implementation Report
- Testing and Validation Report
- Architecture and Engineering Notes
- Deployment and Setup Guide
- Project Overview

These documents describe the implementation, validation results, design decisions, deployment process and project usage in greater detail.
