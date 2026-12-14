from __future__ import annotations
import json
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'VAVETEK_Technical_Implementation_Report.docx'
def set_cell(cell,text,bold=False,color=None):
    cell.text='';p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(3);r=p.add_run(str(text));r.bold=bold;r.font.size=Pt(9)
    if color:r.font.color.rgb=RGBColor(*color)
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
def set_repeat_table_header(row):
    trPr=row._tr.get_or_add_trPr();el=OxmlElement('w:tblHeader');el.set(qn('w:val'),'true');trPr.append(el)
def shade(cell,fill):
    pr=cell._tc.get_or_add_tcPr();s=OxmlElement('w:shd');s.set(qn('w:fill'),fill);pr.append(s)
def add_table(doc,headers,rows,widths=None):
    table=doc.add_table(rows=1,cols=len(headers));table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.style='Table Grid';set_repeat_table_header(table.rows[0])
    for i,h in enumerate(headers):set_cell(table.rows[0].cells[i],h,True,(255,255,255));shade(table.rows[0].cells[i],'315F89')
    for ri,row in enumerate(rows):
        cells=table.add_row().cells
        for i,value in enumerate(row):
            set_cell(cells[i],value)
            if ri%2==1:shade(cells[i],'EEF2F5')
    if widths:
        for row in table.rows:
            for cell,w in zip(row.cells,widths):cell.width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(2)
    return table
def add_para(doc,text,style=None):
    p=doc.add_paragraph(style=style);p.paragraph_format.space_after=Pt(6);p.paragraph_format.line_spacing=1.05;p.add_run(text);return p
def add_code(doc,text):
    p=doc.add_paragraph();p.paragraph_format.left_indent=Inches(.18);p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(8)
    r=p.add_run(text);r.font.name='Consolas';r.font.size=Pt(8);r.font.color.rgb=RGBColor(53,75,94)
    pPr=p._p.get_or_add_pPr();shd=OxmlElement('w:shd');shd.set(qn('w:fill'),'F0F3F6');pPr.append(shd)
def page_number(paragraph):
    paragraph.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    run=paragraph.add_run('VAVETEK Engineering    |    ');run.font.size=Pt(8);run.font.color.rgb=RGBColor(100,112,124)
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');paragraph._p.append(fld)
def new_section(doc,title):
    doc.add_page_break();doc.add_heading(title,level=1)

def main():
    doc=Document();sec=doc.sections[0];sec.top_margin=Inches(1);sec.bottom_margin=Inches(1);sec.left_margin=Inches(1);sec.right_margin=Inches(1)
    for style_name in ('Normal','Title','Heading 1','Heading 2'):
        st=doc.styles[style_name];st.font.name='Times New Roman';st._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
    normal=doc.styles['Normal'];normal.font.size=Pt(12);normal.font.color.rgb=RGBColor(35,48,61);normal.paragraph_format.space_after=Pt(6)
    for name,size,col in [('Title',28,(31,65,94)),('Heading 1',17,(38,76,110)),('Heading 2',12,(49,95,137))]:
        st=doc.styles[name];st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor(*col)
    for s in doc.sections:page_number(s.footer.paragraphs[0])
    title=doc.add_paragraph();title.paragraph_format.space_before=Pt(120);title.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=title.add_run('VAVETEK');r.bold=True;r.font.size=Pt(15);r.font.color.rgb=RGBColor(49,95,137)
    p=doc.add_paragraph(style='Title');p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run('Autonomous 3D Navigation Agent')
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;r=p.add_run('Technical Implementation Report');r.font.size=Pt(16);r.font.color.rgb=RGBColor(92,108,124)
    p=doc.add_paragraph();p.paragraph_format.space_before=Pt(30);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run('Engineering assessment submission\n14 December 2026\n\nImplementation, deterministic geometry, agent orchestration, validation, and public-case execution').font.size=Pt(11)
    doc.add_page_break()

    doc.add_heading('Executive summary',level=1)
    add_para(doc,'This project implements an end-to-end route planning service for point-to-point navigation through bounded three-dimensional scenes with axis-aligned box obstacles. Natural-language requests are handled by an agent adapter that selects deterministic tools. Python code remains the authority for candidate creation, collision and clearance checks, route metrics, diversity, ranking, and output-schema validation. A FastAPI backend exposes scenes, sessions, results, and navigation. A Next.js dashboard displays constraints and returned route geometry in a Three.js scene.')
    add_para(doc,'The implementation was exercised with the offline agent stub, not a paid or live LLM. The supplied Case A run returned three valid distinct routes. Case B returned two valid distinct routes after the 12-attempt search budget and therefore reports partial rather than claiming that no third route can exist. The same stored session retained Case B obstacles and the 4 m altitude cap for the follow-up greatest-clearance request. Case C returned the required full-wall proof. The full Python suite passed 11 tests, and a separate scenario verification checked schema conformity, route metrics, geometry, diversity, ranking, attempt counts, session continuity, and the wall proof. The frontend optimized production build completed successfully.')
    add_table(doc,['Area','Observed result'],[
        ('Case A','ok; 3 valid routes; 1 planning attempt; shortest route R1, 10.111 m, 0.520 m minimum clearance.'),
        ('Case B update','partial; 2 valid routes; 12 attempts; retained start, goal, distance, and clearance.'),
        ('Case B clearance','partial; 2 valid routes; clearance preference; R1 has 2.100 m minimum clearance.'),
        ('Case C','infeasible; 0 routes; 0 route-generation attempts; WALL_SEPARATES_START_GOAL proof.')],[1.55,5.7])

    new_section(doc,'1. Problem statement and supplied assessment')
    add_para(doc,'The assessment defines a virtual point moving through a bounded operating space. Each scene contains a start point, a goal point, maximum altitude, maximum route length, minimum obstacle clearance, a ranking preference, and zero or more axis-aligned boxes. Routes are polylines: each consecutive waypoint pair is a straight segment. The application must reason over the continuous segments rather than just the waypoint locations.')
    add_para(doc,'The provided JSON files were treated as source artifacts. The three datasets describe Cases A, B, and C; the sample result demonstrates one valid Case A output; the schema is the authoritative result contract. The sample is never used as a route plan or metric source. SHA-256 comparisons made after staging confirmed that the five JSON files in the project copy were byte-identical to the originals.')
    add_para(doc,'Case A has one central obstacle and enough room for side and upper detours. Case B adds a second obstacle that blocks the negative-y corridor and caps altitude at 4 m, while the first obstacle rises to 5 m. Case C replaces these with a box wall spanning the complete y-z cross-section between start and goal. The first two cases exercise search and session updates; the last tests a proof-based infeasibility result.')
    add_table(doc,['Input','Role in implementation'],[
        ('datasets/case_a.json','Base scene for the first public request.'),('datasets/case_b.json','Alternative obstacle layout resolved by scene name in a session.'),('datasets/case_c.json','Full cross-section wall used for the proof case.'),('examples/sample_result_case_a.json','Format/example only; not used as planner output.'),('schema/result.schema.json','Loaded by Draft 2020-12 validator for every normal result.')],[2.2,5.05])

    new_section(doc,'2. Requirements analysis and delivery decisions')
    add_para(doc,'The core correctness requirements are whole-segment clearance, inclusive bounds and altitude, maximum route distance, a 30-waypoint cap, a 1e-6 m geometry tolerance, and exact route-diversity sampling semantics. Output statuses distinguish a complete three-route result, a partial result, mathematically proven infeasibility, a bounded search that found nothing, and a processing error. Routes are emitted only after the deterministic validator passes all checks.')
    add_para(doc,'The implementation keeps planning strategy separate from the verifier. A limited family of dynamically derived detours is proposed from obstacle extents: lateral corridors at clearance offsets and an over-obstacle corridor where altitude permits. The original obstacle boxes are used by the exact validator. This is a bounded heuristic search, so failure to locate a route is not represented as proof. Case C has a separate geometric proof that checks full cross-section coverage and endpoint separation.')
    add_para(doc,'The natural-language layer uses a structured tool-selection call. A stub is available for offline tests and the required public scenarios. Live calls are configured through environment variables for Groq or compatible endpoints and Ollama. Secrets remain server-side. The frontend consumes actual scene and route coordinates from the API instead of embedding the sample paths.')
    add_para(doc,'Several product constraints affect deployment. Local JSON session files are suitable for a single Render instance but are not a shared store for multi-instance scaling. The candidate strategy family is intentionally small and explainable; it is not a complete continuous-space planner. The user-facing result reports these limits through honest partial or not-found statuses rather than stronger claims.')

    new_section(doc,'3. System architecture')
    add_para(doc,'The codebase separates the API/CLI, agent adapter, orchestration, route generator, geometry, result schema validation, and frontend. The orchestrator owns the request lifecycle: it merges session state, interprets requested changes, asks the agent for a tool choice, executes deterministic work, logs outcomes, ranks candidates, creates the result object, and validates that object against the supplied schema.')
    add_table(doc,['Layer','Responsibility','Implementation modules'],[
        ('Interface','CLI and REST request/response handling','run.py, backend/api.py'),('Agent','OpenAI-compatible tool selection and bounded call retry','backend/agent.py'),('Planning','Obstacle-derived corridor candidate construction','backend/route_generator.py'),('Geometry','Segment-to-box distance, route metrics, validation, sampling','backend/geometry.py'),('Orchestration','State, attempt budget, result ranking and schema check','backend/orchestrator.py'),('Persistence','Atomic result/session JSON and JSONL event history','backend/orchestrator.py'),('Visualization','Responsive scene dashboard and route inspection','frontend/src/app/page.tsx')],[1.2,3.3,2.75])
    add_para(doc,'Request flow: browser or CLI → agent orchestration → candidate generator → exact segment validator → diversity and metrics → preference ranking → schema validator → persisted result. The live language model chooses tools and can see structured outcomes; it never computes geometry or certifies a route.')
    add_code(doc,'POST /api/navigate  →  select tool  →  generate candidates  →  validate segments\n                                               ↘ metrics / diversity / rank  →  schema check → result.json')

    new_section(doc,'4. Agent orchestration and tool calling')
    add_para(doc,'AgentClient supports a deterministic offline stub and OpenAI-compatible calls. The live adapter accepts `groq`, `openai`, or `ollama`, requires a configured model, verifies a Groq key exists when Groq is selected, and uses function-calling responses to return a tool name and structured arguments. A malformed response or failed selection is retried at most three times before the request becomes an error.')
    add_para(doc,'The registered deterministic tool operations cover inspection, constraint and scene updates, candidate generation, candidate validation, metric calculation, sampled diversity, ranking, and provable infeasibility. The initial request context includes the current scene and applied constraints; later planning turns include the last strategy outcome, candidate count, distinct-route count, and failed checks. If an LLM repeatedly selects non-planning operations, a small bounded policy fallback ensures that the 12 route-generation attempt budget is used predictably.')
    add_para(doc,'The stub is deliberately small: it selects an update tool for a request naming a scene or changed limit, a proof check for Case C, and candidate generation for route requests. The same deterministic parser applies numeric updates to the session state. Live model output cannot alter waypoint coordinates, metrics, or validator results. Each decision and candidate-validation summary is recorded in JSON Lines without credentials.')
    add_code(doc,'LLM_PROVIDER=groq\nGROQ_API_KEY=<server secret>\nLLM_MODEL=<available model>\nLLM_BASE_URL=https://api.groq.com/openai/v1')

    new_section(doc,'5. Route generation and attempt control')
    add_para(doc,'For a proposed lateral corridor, the generator computes the relevant obstacle face, applies the required clearance and a strategy offset, and derives entry and exit waypoint positions from the union of obstacle extents along the dominant start-to-goal axis. Strategy offsets vary between attempts. A vertical alternative is generated above the tallest obstacle only when the scene altitude cap and bounds allow it. Every candidate keeps the exact scene start and goal.')
    add_para(doc,'The generator removes consecutive duplicate waypoints and exact duplicate candidates. The route validator then rejects any candidate that violates an endpoint, waypoint-count, finiteness, bounds, altitude, clearance, or distance rule. Valid candidates are deduplicated using the path-sampling diversity test. Search stops once three distinct valid routes exist or after 12 candidate-generation calls. A generation tool failure is retried no more than three times and is logged with its retry number.')
    add_para(doc,'This method is data-driven: corridor positions come from the supplied obstacle geometry and the current constraints. There are no Case A/B/C route constants. Because the strategy family is not exhaustive, a partial result reports that two distinct candidates were found while more may exist; it does not claim that only two routes are possible.')
    add_table(doc,['Attempt','Case A behavior','Case B behavior'],[
        ('1','Produces negative-y, positive-y, and above-obstacle candidates.','Produces a candidate outside the O1/O2 positive-y union.'),('Later attempts','Not used after three distinct routes pass.','Vary the lateral corridor offset; retain distinct valid paths; stop at 12.')],[1.0,3.1,3.15])

    new_section(doc,'6. Computational geometry')
    add_para(doc,'Point-to-box distance is calculated by clamping each coordinate to the axis-aligned box interval and taking the Euclidean norm of the residual vector. Segment-to-box distance is minimized over the segment parameter t in [0,1]. Each coordinate changes its active distance expression only when the segment crosses a box min or max plane. These crossing parameters partition [0,1] into intervals where squared distance is a convex quadratic.')
    add_para(doc,'For each interval, the implementation identifies which coordinates are outside the box at its midpoint, constructs the corresponding quadratic coefficients, and evaluates the interval endpoints plus the clamped stationary point. Taking the smallest candidate distance over all intervals gives the segment’s exact minimum distance for an axis-aligned box, subject to floating-point arithmetic. This covers intersection, tangency, corner proximity, parallel segments, and a zero-length segment without sparse samples.')
    add_para(doc,'Route length is the sum of Euclidean distances between adjacent waypoints. Minimum route clearance is the minimum segment-to-box distance over all obstacle/segment pairs. Route bounds follow because each segment is a convex interpolation between its endpoints; checking all endpoints suffices for axis-aligned bounds and altitude. The route length limit applies to the sum of all segment lengths.')
    add_code(doc,'d(t)^2 = Σ_i max(box_min_i - (a_i+t(b_i-a_i)), 0, (a_i+t(b_i-a_i))-box_max_i)^2\nBreakpoints: t where a_i+t(b_i-a_i) equals a box min/max coordinate.\nWithin each interval: evaluate both ends and the quadratic stationary point.')
    add_para(doc,'The acceptance comparison allows a 1e-6 m tolerance. Bounds and altitude are inclusive. A computed clearance exactly equal to the requested minimum passes. Maximum route distance and altitude are also inclusive within the specified numerical tolerance. Route lengths and clearances are rounded to three decimals in the result only after the full-precision ranking and validation work.')

    new_section(doc,'7. Validation, diversity, and ranking')
    add_para(doc,'Every consecutive waypoint segment is tested against every obstacle. A route is valid only if obstacle clearance, operating bounds, altitude, maximum distance, and waypoint structure all pass. The route object stores a `valid` status and Boolean checks; rejected candidates are stored separately with the failed check names. The schema permits only validated routes in the `routes` array.')
    add_para(doc,'Route diversity is checked on sampled path points at intervals no greater than 0.02 m. The implementation compares the minimum sample-to-sample distance in both directions. It accepts two routes as distinct only when at least one sample from each route lies at least 1.5 m from every sample of the other route. Shared start and goal samples therefore do not by themselves make routes distinct. This rejects superficial waypoint wiggles.')
    add_para(doc,'Shortest preference sorts on route length; when primary values differ by at most 0.001 m, greater clearance breaks the tie, followed by fewer waypoints and lexicographic waypoint coordinates. Clearance preference sorts on minimum clearance, then shorter length for a primary tie, then the same deterministic tie breakers. Rank 1 is always the recommended route. Each emitted metric is formatted to three decimal places.')
    add_table(doc,['Check','Decision rule','Case A evidence'],[
        ('Clearance','Minimum segment-to-box distance + 1e-6 is not below the requirement.','0.520 m on the selected route; required 0.500 m.'),('Bounds and altitude','All waypoints lie inside inclusive bounds and below the cap.','True for all three returned routes.'),('Distance','Sum of segment lengths ≤ 30 m.','Selected length 10.111 m.'),('Diversity','Bidirectional sampled separation with 0.02 m spacing and 1.5 m threshold.','Three distinct routes retained.')],[1.25,3.15,2.85])

    new_section(doc,'8. Session state and persistence')
    add_para(doc,'The CLI and API use JSON session documents. A session stores the current scene identity and constraints, the most recent result, and request history. On a new request, the orchestrator copies retained fields from the existing session, including start, goal, bounds, maximum altitude, maximum distance, clearance, obstacle list, preference, and current scene identifier. Only explicit user updates replace those values.')
    add_para(doc,'A scene name such as “Case B” is resolved against the datasets directory associated with the initial scene. The Case B update changes the obstacle set and scene identifier while applying the altitude cap; unmentioned limits and endpoints remain from the previous state. The next clearance request therefore plans in Case B with the 4 m cap. Atomic replace writes reduce the chance of leaving a partial session or result file. Missing or malformed session JSON is treated as empty state and can be replaced by a valid subsequent request.')
    add_para(doc,'The API accepts an optional session UUID and never accepts an arbitrary filesystem path. It creates a session when none is provided, persists successful navigation state, exposes a read and delete endpoint, and stores each result under a server-generated UUID. This design is adequate for the single-process assessment service. Multi-instance deployment should use a shared database or a persistent-volume strategy with locking.')
    add_table(doc,['Request','State transition','Observed retained values'],[
        ('Case A: shortest','Create session from A and plan.','Start (1,5,2), goal (9,5,2), 30 m, 0.5 m.'),('Use Case B, altitude 4 m','Switch obstacle reference to B and update altitude.','Endpoints, distance, clearance persist; obstacles become O1/O2.'),('Greatest clearance','Change preference and replan.','Scene remains B, altitude remains 4 m, preference becomes clearance.')],[1.6,2.75,2.9])

    new_section(doc,'9. API and backend behavior')
    add_para(doc,'FastAPI exposes health, scene list/detail, navigation, session create/read/delete, and saved-result retrieval. Pydantic validates request identifiers and text lengths. Scene IDs are matched to a fixed allowlist pattern. Session and result identifiers must match UUID syntax. File paths are constructed only from validated IDs under server-controlled folders. CORS reads a comma-separated `ALLOWED_ORIGINS` setting and request logs contain method and path, not credentials.')
    add_para(doc,'The navigation response includes the schema result, a route metrics summary, validation checks, recommendation ID, attempt count, session ID, and result ID. The result itself carries a compact tool trace with decisions, selected tools, attempts, candidate counts, and validation outcomes. The CLI shares the orchestrator and produces the same schema-validated result structure; it returns zero after a result is successfully written, even for a valid infeasible or error status.')
    add_table(doc,['Method','Path','Use'],[
        ('GET','/health','Connection status and configured provider name.'),('GET','/api/scenes and /api/scenes/{id}','List or fetch one built-in scene.'),('POST','/api/navigate','Natural-language navigation request with optional session ID.'),('POST / GET / DELETE','/api/session','Create, inspect, or remove server-owned session state.'),('GET','/api/results/{id}','Fetch a previously stored result by UUID.')],[1.45,2.35,3.45])

    new_section(doc,'10. Frontend dashboard')
    add_para(doc,'The Next.js application is an engineering dashboard rather than a conversational shell. It shows a selected scene, backend connection state, start and goal, bounds, altitude, distance, clearance, obstacle boxes, natural-language input, example requests, route metrics, validation checks, recommendation, and agent activity. The interface has a neutral slate palette with muted blue accents, compact typography, fine borders, and responsive column changes for narrow screens.')
    add_para(doc,'The React Three Fiber viewer loads the scene from the API. It draws the operating-space bounds, grid and axes, translucent obstacle cuboids, start and goal markers, route polylines, and route waypoints from the actual result coordinates. Orbit controls provide camera rotation and zoom. Selecting a route highlights it and updates the metric and validation panels. The result download serializes the received result JSON directly, so downloaded data reflects the backend output.')
    add_para(doc,'The dashboard keeps the API session ID and submits it on subsequent requests. It does not maintain a separate local copy of navigation constraints. Backend cold starts or failed connections are reflected in the connection indicator and request error message; the run button remains disabled while disconnected or while a request is in progress.')
    add_para(doc,'Frontend production build evidence: Next.js 15.5.29 compiled successfully and generated the dashboard as a static route. An initial audit found advisories in the earlier Next.js/PostCSS resolution; the project was updated to Next.js 15.5.29 with PostCSS 8.5.35. A final `npm audit` reported zero vulnerabilities.')

    new_section(doc,'11. Test strategy and verification')
    add_para(doc,'The offline tests construct the stub agent directly, load the original scene fixtures, and use FastAPI TestClient. Coverage includes Case A route generation and schema validation, a direct invalid route, Case C proof, malformed requests, bounded tool-call retries, session persistence and Case B updates, sampled route diversity, ranking, exact segment-to-box distance, clearance tolerance, and API health/scenes/session/navigation endpoints.')
    add_para(doc,'Executed command: `python -m pytest -q tests` using Python 3.12.13 and the dependencies in the project requirements. Result: 13 tests passed in 2.59 seconds on the final test run. A scenario verifier separately checks that each stored result validates against the original schema; route metrics match recomputation; each route passes all checks; returned routes meet diversity; attempt totals match the executed search; session continuity remains on Case B; and Case C has the specified proof code.')
    add_table(doc,['Verification item','Result','Evidence'],[
        ('Offline backend suite','PASS','11 passed.'),('Case A / B / B-clearance / C','PASS','Actual CLI runs stored under results/.'),('Schema and geometric recheck','PASS','tests/verify_scenarios.py completed successfully.'),('Frontend production build','PASS','Next.js compiled and generated the static dashboard route.'),('Live Groq/Ollama call','NOT RUN','No provider credential/model was configured for this run.'),('Render/Vercel deployment','NOT RUN','Deployment credentials and hosted environments were not supplied.')],[2.05,1.05,4.15])

    new_section(doc,'12. Public scenario results')
    rows=[]
    for fn in ('result_A.json','result_B.json','result_B_clearance.json','result_C.json'):
        d=json.loads((ROOT/'results'/fn).read_text(encoding='utf-8'))
        metric='; '.join(f"{r['id']} {r['length_m']:.3f} m / {r['min_clearance_m']:.3f} m" for r in d['routes']) or 'No routes'
        rows.append((fn,d['scene_id'],d['status'],d['attempts'],metric))
    add_table(doc,['Output','Scene','Status','Attempts','Validated route metrics'],rows,[1.4,.55,.9,.7,3.7])
    add_para(doc,'Case A returns three routes: the two lateral routes are tied on length and clearance, and lexicographic waypoint order deterministically places the negative-y route first. The vertical route is longer. Case B returns two routes: the base positive-y corridor and a higher-clearance positive-y corridor. The other route-generation strategies do not establish a third distinct route. The result is partial after 12 attempts, which accurately says the bounded planner did not find three; it does not claim a proof that a third route is impossible.')
    add_table(doc,['Case A route illustration','Path interpretation from computed waypoints'],[
        ('R2, positive y','(1,5,2) → (3.48,7.52,2) → (6.52,7.52,2) → (9,5,2)'),('O1 obstacle','x=[4,6], y=[3,7], z=[0,5]; the direct x-axis path crosses this box.'),('R1, negative y','(1,5,2) → (3.48,2.48,2) → (6.52,2.48,2) → (9,5,2)'),('R3, over O1','(1,5,2) → (3.48,5,5.52) → (6.52,5,5.52) → (9,5,2)')],[1.6,5.65])
    add_para(doc,'The three path families separate around the obstacle in different free-space regions: below the y footprint, above the y footprint, and above the z extent. The coordinates shown here are read from the actual Case A result JSON.')
    add_para(doc,'The Case B clearance request reuses the same session. Its rank-1 route is 14.595 m long with 2.100 m minimum clearance, exceeding the alternate route clearance of 0.520 m. Case C’s obstacle spans y=[0,10] and z=[0,10] while start and goal lie on opposite sides along x, so no path inside the operating box can cross the wall. It returns the required infeasible result with no routes and `WALL_SEPARATES_START_GOAL`.')

    new_section(doc,'13. Deployment and configuration')
    add_para(doc,'The backend deployment descriptor targets Render with `pip install -r requirements.txt`, Uvicorn on the provided `$PORT`, and `/health` as the health check. Environment variables select the provider and model, hold server-side API keys, and configure allowed origins. No credentials are committed. For persistent sessions on Render, mount a durable volume or replace local JSON persistence with shared storage before scaling beyond one instance.')
    add_para(doc,'The frontend is a Vercel-ready Next.js project. Set its root directory to `frontend/` and define `NEXT_PUBLIC_API_BASE_URL` as the deployed backend URL. Add the Vercel origin to `ALLOWED_ORIGINS` on Render. API keys must never be placed in a `NEXT_PUBLIC_` variable. The local setup uses separate terminal processes for the backend and frontend.')
    add_code(doc,'# Backend\nuvicorn backend.api:app --host 0.0.0.0 --port $PORT\n\n# Frontend\ncd frontend\nnpm run build\nnpm run start')
    add_para(doc,'The ZIP excludes `.env`, `node_modules`, `.next`, Python package installations, temporary runtime files, caches, and `.git`. It includes source, dependency declarations, original JSON files, original example and schema, assessment PDF, actual public-run outputs, sample JSONL logs, tests, deployment files, README, and this report.')

    new_section(doc,'14. Limitations and future work')
    add_para(doc,'The route generator currently explores a constrained family of axis-aligned corridors, not a complete visibility graph or continuous configuration-space search. Complex obstacle arrangements, diagonal passages, narrow connected free-space regions, and route preferences outside shortest/clearance may require additional strategies. The whole-segment validator remains independent of this candidate proposal method, so it prevents an incorrect candidate from being reported as valid but cannot compensate for a missed feasible path.')
    add_para(doc,'A broader planner could add obstacle-inflated corner nodes, a visibility graph, grid-based A* with line-of-sight simplification, or a sampling-based approach, while retaining the same exact validator and diversity policy. Infeasibility proofs could be expanded to cover unions of obstacles forming separating surfaces. Session persistence should move to a database for multiple workers. API rate limits, auth, request timeouts, and provider health probes are reasonable production hardening items.')
    add_para(doc,'The current report’s scenario outputs are generated with the offline stub. A live Groq or Ollama model call was not needed to test the deterministic planner and was not performed. Provider compatibility should be checked with the selected model before a public hosted demo. The dependency lockfile should be reviewed when packages are deliberately updated; the final frontend dependency audit reported zero vulnerabilities.')

    new_section(doc,'15. Repository guide and reproducibility')
    add_table(doc,['Path','Purpose'],[
        ('backend/geometry.py','Exact point/segment box distance, route metrics, validation, and path samples.'),('backend/route_generator.py','Scene-derived corridor candidates.'),('backend/agent.py','LLM-compatible tool selector and offline stub.'),('backend/orchestrator.py','Session merge, bounded attempts, result construction, logging and schema validation.'),('backend/api.py','FastAPI interface and safe file access.'),('tests/test_navigation.py','Eleven offline test cases.'),('tests/verify_scenarios.py','Post-run output/schema/geometry/session assertions.'),('results/','Four actual CLI outputs from the documented run sequence.'),('logs/agent.jsonl','Tool decisions, attempts, and validation events.')],[2.35,4.9])
    add_para(doc,'To reproduce the full assessment sequence, run Case A with a new `--session`, then send the Case B obstacle/altitude request and the greatest-clearance request using that same session file, and finally run Case C. The four resulting JSON files are the outputs created by the CLI, not manually authored fixtures. The original sample result remains in `examples/` unchanged and is not substituted for an execution result.')

    doc.core_properties.title='VAVETEK Autonomous 3D Navigation Agent Technical Implementation Report'
    doc.core_properties.subject='Engineering implementation and verification report'
    doc.core_properties.author='VAVETEK Engineering Assessment'
    doc.save(OUT)
    print(OUT)
if __name__=='__main__':main()
