"""FastAPI service with server-owned scene, session and result files."""
import json, logging, os, re, uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from jsonschema import Draft202012Validator
from .agent import AgentClient
from .orchestrator import ROOT, navigate, read_json, atomic_json

app=FastAPI(title='VAVETEK Autonomous 3D Navigation Agent',version='1.0.0')
logging.basicConfig(level=os.getenv('LOG_LEVEL','INFO'));logger=logging.getLogger('vavetek.api')
origins=[x.strip() for x in os.getenv('ALLOWED_ORIGINS','http://localhost:3000').split(',') if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_methods=['GET','POST','DELETE'],allow_headers=['Content-Type','Authorization'])
DATA=ROOT/'datasets';SESS=ROOT/'sessions';RESULTS=ROOT/'results'
for d in (SESS,RESULTS):d.mkdir(exist_ok=True)
class NavRequest(BaseModel):
    scene_id:str=Field(min_length=1,max_length=30)
    request:str=Field(min_length=1,max_length=4000)
    session_id:str|None=None
class SessionCreate(BaseModel): scene_id:str=Field(default='A',min_length=1,max_length=30)

def scene_path(sid):
    m=re.fullmatch(r'(?:case[_-]?)?([abc])',sid.strip(),re.I)
    if not m:raise HTTPException(404,'Unknown scene ID')
    p=DATA/f'case_{m.group(1).lower()}.json'
    if not p.is_file():raise HTTPException(404,'Scene file not found')
    return p
def safe_id(sid):
    if not re.fullmatch(r'[0-9a-f-]{36}',sid,re.I):raise HTTPException(400,'Invalid identifier')
    return sid
@app.middleware('http')
async def request_log(request,call_next):
    logger.info('request method=%s path=%s',request.method,request.url.path)
    response=await call_next(request);return response
@app.get('/health')
def health():return {'status':'ok','provider':os.getenv('LLM_PROVIDER','groq')}
@app.get('/api/scenes')
def scenes():return [read_json(DATA/f'case_{x}.json') for x in 'abc']
@app.get('/api/scenes/{scene_id}')
def get_scene(scene_id:str):return read_json(scene_path(scene_id))
@app.post('/api/navigate')
def api_navigate(body:NavRequest):
    sp=None;sid=body.session_id or str(uuid.uuid4())
    if body.session_id:
        safe_id(sid);sp=SESS/f'{sid}.json'
        if not sp.is_file():raise HTTPException(404,'Session not found')
        try:session=read_json(sp)
        except (json.JSONDecodeError,OSError):
            logger.warning('malformed session reset session_id=%s',sid);session=None
        if not isinstance(session,dict):session=None
    else:sp=SESS/f'{sid}.json';session=None
    try:
        scp=scene_path(body.scene_id);scene=read_json(scp)
        result,updated=navigate(scene,body.request,session,AgentClient(),DATA,sid)
    except HTTPException:raise
    except Exception as exc:
        logger.exception('navigation failed')
        message=str(exc);lower=message.lower()
        code='LLM_FAILURE' if any(x in lower for x in ('llm','groq','openai','model')) else 'TOOL_FAILURE' if 'tool' in lower else 'OTHER'
        result={'schema_version':'1.0','scene_id':body.scene_id.upper(),'request':body.request,'status':'error','preference':None,'constraints_applied':None,'routes':[],'recommended_route_id':None,'attempts':0,'max_attempts':12,'error':{'code':code,'message':message},'explanation':'The request could not be completed because the agent or a required tool failed.'}
        Draft202012Validator(read_json(ROOT/'schema'/'result.schema.json')).validate(result)
        updated=(session or {}).get('scene')
    history=(session or {}).get('history',[]);history.append({'request':body.request,'scene_id':result['scene_id'],'status':result['status'],'attempts':result['attempts']})
    atomic_json(sp,{'scene':updated,'last_result':result,'history':history})
    rid=str(uuid.uuid4());atomic_json(RESULTS/f'{rid}.json',result)
    metrics=[{'id':r['id'],'length_m':r['length_m'],'min_clearance_m':r['min_clearance_m'],'waypoint_count':len(r['waypoints']),'validation':r['validation']} for r in result['routes']]
    return {'result':result,'metrics':metrics,'validation_checks':[r['validation'] for r in result['routes']],'recommendation':result['recommended_route_id'],'attempt_count':result['attempts'],'session_id':sid,'result_id':rid}
@app.post('/api/session')
def create_session(body:SessionCreate|None=None):
    sid=str(uuid.uuid4());sc=read_json(scene_path(body.scene_id if body else 'A'))
    atomic_json(SESS/f'{sid}.json',{'scene':sc,'last_result':None,'history':[]})
    return {'session_id':sid,'scene':sc}
@app.get('/api/session/{session_id}')
def get_session(session_id:str):
    p=SESS/(safe_id(session_id)+'.json')
    if not p.is_file():raise HTTPException(404,'Session not found')
    return read_json(p)
@app.delete('/api/session/{session_id}')
def delete_session(session_id:str):
    p=SESS/(safe_id(session_id)+'.json')
    if p.exists():p.unlink()
    return {'deleted':True}
@app.get('/api/results/{result_id}')
def get_result(result_id:str):
    p=RESULTS/(safe_id(result_id)+'.json')
    if not p.is_file():raise HTTPException(404,'Result not found')
    return read_json(p)
