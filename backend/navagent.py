from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .agent import AgentClient
from .orchestrator import navigate, read_json, atomic_json, ROOT
from jsonschema import Draft202012Validator

def error_result(request,message,code='MALFORMED_INPUT'):
    return {'schema_version':'1.0','scene_id':'unknown','request':request if isinstance(request,str) else str(request),'status':'error','preference':None,'constraints_applied':None,'routes':[],'recommended_route_id':None,'attempts':0,'max_attempts':12,'error':{'code':code,'message':str(message)},'explanation':'The request could not be processed.'}

def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--scene',required=True);p.add_argument('--request',required=True);p.add_argument('--out',required=True);p.add_argument('--session');p.add_argument('--stub-llm',action='store_true');args=p.parse_args(argv)
    out=Path(args.out); session_path=Path(args.session) if args.session else None; result=None; updated_scene=None
    try:
        scene_path=Path(args.scene).resolve();scene=read_json(scene_path)
        try:session=read_json(session_path) if session_path and session_path.exists() else None
        except (json.JSONDecodeError,OSError):session=None
        if not isinstance(session,dict):session=None
        client=AgentClient(stub=args.stub_llm or __import__('os').getenv('LLM_PROVIDER','').lower()=='stub')
        result,updated_scene=navigate(scene,args.request,session,client,scene_path.parent,str(session_path.resolve()) if session_path else None)
    except Exception as exc:
        message=str(exc).lower()
        code='LLM_FAILURE' if any(x in message for x in ('llm','groq','openai','model')) else 'TOOL_FAILURE' if 'tool' in message or 'route generation' in message else 'MALFORMED_INPUT'
        result=error_result(args.request,exc,code)
        Draft202012Validator(read_json(ROOT/'schema'/'result.schema.json')).validate(result)
    atomic_json(out,result)
    if session_path:
        try:prior=read_json(session_path) if session_path.exists() else {}
        except (json.JSONDecodeError,OSError):prior={}
        history=prior.get('history',[]) if isinstance(prior,dict) else []
        history.append({'request':args.request,'scene_id':result['scene_id'],'status':result['status'],'attempts':result['attempts']})
        atomic_json(session_path,{'scene':updated_scene or (prior.get('scene') if isinstance(prior,dict) else None),'last_result':result,'history':history})
    print(json.dumps({'status':result['status'],'attempts':result['attempts'],'routes':len(result['routes'])}));return 0

if __name__=='__main__':raise SystemExit(main())
