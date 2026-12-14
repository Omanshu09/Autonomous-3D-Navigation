from __future__ import annotations
import json, math, os, re, time, uuid
from functools import cmp_to_key
from pathlib import Path
from jsonschema import Draft202012Validator
from .geometry import validate_route, routes_distinct
from .route_generator import generate_candidates

ROOT=Path(__file__).resolve().parents[1]; MAX_ATTEMPTS=12
def read_json(path):
    with open(path,encoding='utf-8') as f:return json.load(f)
def atomic_json(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8'); tmp.replace(path)
def log_event(event):
    p=ROOT/'logs'/'agent.jsonl'; p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a',encoding='utf-8') as f:f.write(json.dumps({'timestamp':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**event},separators=(',',':'))+'\n')
def constraints(s):return {'start':s['start'],'goal':s['goal'],'max_altitude':s['max_altitude'],'max_distance':s['max_distance'],'clearance':s['clearance'],'obstacle_ids':[o['id'] for o in s['obstacles']]}
def proven_infeasibility(s):
    for o in s['obstacles']:
        for axis in range(3):
            if (s['start'][axis]<o['min'][axis] and s['goal'][axis]>o['max'][axis]) or (s['goal'][axis]<o['min'][axis] and s['start'][axis]>o['max'][axis]):
                cross=[i for i in range(3) if i!=axis]
                if all(o['min'][i]<=s['bounds']['min'][i]+1e-6 and o['max'][i]>=s['bounds']['max'][i]-1e-6 for i in cross):
                    return {'kind':'proven','code':'WALL_SEPARATES_START_GOAL','reason':f"Obstacle {o['id']} spans the full operating cross-section and separates start from goal."}
    return None
def parse_updates(scene,request,scene_dir):
    s=json.loads(json.dumps(scene)); t=request.lower()
    m=re.search(r'case\s*([abc])',t)
    if m:
        other=read_json(scene_dir/f'case_{m.group(1)}.json'); s['id']=other['id']; s['obstacles']=other['obstacles']
    for key,pattern in [('max_altitude',r'(?:altitude(?: cap| limit)?|max(?:imum)? altitude)\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)'),('max_distance',r'(?:max(?:imum)? distance|distance limit)\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)'),('clearance',r'(?:clearance|min(?:imum)? clearance)\s*(?:to|of|=)?\s*(\d+(?:\.\d+)?)')]:
        m=re.search(pattern,t)
        if m:s[key]=float(m.group(1))
    if any(x in t for x in ('greatest clearance','maximum clearance','most clearance','clearance preference')):s['preference']='clearance'
    elif any(x in t for x in ('shortest','shorter route')):s['preference']='shortest'
    return s
def _result(scene,request,status,pref,applied,routes,attempts,explanation,extra=None):
    out={'schema_version':'1.0','scene_id':scene['id'],'request':request,'status':status,'preference':pref,'constraints_applied':applied,'routes':routes,'recommended_route_id':routes[0]['id'] if routes else None,'attempts':attempts,'max_attempts':MAX_ATTEMPTS,'explanation':explanation}
    if extra:out.update(extra)
    Draft202012Validator(read_json(ROOT/'schema'/'result.schema.json')).validate(out)
    return out
def navigate(scene,request,session=None,client=None,scene_dir=None,session_id=None):
    if not isinstance(request,str) or not request.strip():raise ValueError('Request must be a non-empty string')
    trace=[]
    def emit(event):
        event.setdefault('session_id',session_id)
        event.setdefault('scene_id',current.get('id') if 'current' in locals() else scene.get('id'))
        trace.append({k:v for k,v in event.items() if k in ('decision','tool','attempt','retry','candidate_count','valid_count','failed_checks','result')})
        log_event(event)
    current=json.loads(json.dumps(scene))
    if session and isinstance(session.get('scene'),dict):
        for k in ('id','start','goal','bounds','max_altitude','max_distance','clearance','obstacles','preference'):
            if k in session['scene']:current[k]=session['scene'][k]
    current=parse_updates(current,request,scene_dir or ROOT/'datasets'); pref=current.get('preference','shortest'); applied=constraints(current)
    tools=['inspect_constraints','update_constraints','resolve_scene','generate_candidates','validate_routes','calculate_metrics','check_diversity','rank_routes','check_infeasibility']
    last_outcome=None; last_candidates=[]
    action=client.select_action(request,tools,{'updated':False,'attempt':0,'scene_id':current['id'],'constraints':applied,'last_result':last_outcome}) if client else {'tool':'check_infeasibility'}
    emit({'scene_id':current['id'],'decision':'select initial tool','tool':action.get('tool'),'arguments':{},'attempt':0})
    proof=proven_infeasibility(current)
    if proof:
        res=_result(current,request,'infeasible',pref,applied,[],0,proof['reason'],{'shortfall':proof});res['trace']=trace;return res,current
    valid=[]; rejected=[]; attempts=0; decisions=1; nonplanning_decisions=0
    while attempts<MAX_ATTEMPTS:
        # The agent selects the next tool; this tool executes deterministic candidate generation.
        if decisions>1:
            action=client.select_action(request,tools,{'updated':True,'attempt':attempts,'scene_id':current['id'],'constraints':applied,'last_result':last_outcome}) if client else {'tool':'generate_candidates'}
        decisions+=1
        if action.get('tool') not in {'generate_candidates','inspect_constraints','update_constraints','resolve_scene','validate_routes','calculate_metrics','check_diversity','rank_routes','check_infeasibility'}: raise RuntimeError('Malformed tool selection from LLM')
        if action['tool']=='update_constraints':
            emit({'scene_id':current['id'],'decision':'apply request updates','tool':action['tool'],'arguments':{},'attempt':attempts});nonplanning_decisions+=1
            last_outcome={'tool':'update_constraints','constraints':applied}
            if nonplanning_decisions<3:continue
            action={'tool':'generate_candidates'}
        if action['tool'] in ('inspect_constraints','resolve_scene','check_infeasibility','calculate_metrics','check_diversity','rank_routes','validate_routes'):
            from .tool_registry import dispatch
            args=dict(action)
            args.setdefault('routes',last_candidates)
            args.setdefault('route_a',last_candidates[0] if last_candidates else [])
            args.setdefault('route_b',last_candidates[1] if len(last_candidates)>1 else [])
            if action['tool']=='rank_routes':args['routes']=[{'waypoints':r['waypoints'],'length_m':r['length'],'min_clearance_m':r['clear']} for r in valid]
            output=dispatch(action['tool'],args,current,{'scene_dir':str(scene_dir or ROOT/'datasets')})
            emit({'scene_id':current['id'],'decision':'execute selected deterministic tool','tool':action['tool'],'arguments':{k:v for k,v in args.items() if k in ('strategy','preference')},'attempt':attempts,'result':str(output)[:500]})
            last_outcome={'tool':action['tool'],'result':output}
            nonplanning_decisions+=1
            if nonplanning_decisions<3:continue
            action={'tool':'generate_candidates'}
        attempts+=1
        nonplanning_decisions=0
        emit({'scene_id':current['id'],'decision':'generate and validate candidates','tool':'generate_candidates','arguments':{'strategy':attempts-1},'attempt':attempts})
        last_error=None
        for retry in range(1,4):
            try:
                candidates=generate_candidates(current,attempts-1);last_error=None;break
            except Exception as exc:
                last_error=exc;emit({'scene_id':current['id'],'decision':'retry failed tool call','tool':'generate_candidates','retry':retry,'error':str(exc)})
        if last_error:raise RuntimeError(f'Route generation failed after 3 tries: {last_error}')
        last_candidates=candidates
        attempt_failed=[]
        for w in candidates:
            checks,length,clear=validate_route(current,w)
            if all(checks.values()):
                if all(routes_distinct(w,r['waypoints']) for r in valid):valid.append({'waypoints':w,'length':length,'clear':clear})
            else:
                failed=[k for k,v in checks.items() if not v];attempt_failed.extend(failed)
                rejected.append({'id':f'X{len(rejected)+1}','waypoints':w,'failed_checks':failed})
        emit({'scene_id':current['id'],'decision':'candidate validation complete','tool':'validate_routes','attempt':attempts,'candidate_count':len(candidates),'valid_count':len(valid),'failed_checks':sorted(set(attempt_failed))})
        last_outcome={'attempt':attempts,'strategy':attempts-1,'candidate_count':len(candidates),'valid_distinct_count':len(valid),'failed_checks':sorted(set(attempt_failed))}
        if len(valid)>=3:break
    def compare(a,b):
        primary=(a['length']-b['length']) if pref=='shortest' else (b['clear']-a['clear'])
        if abs(primary)>0.001:return -1 if primary<0 else 1
        secondary=(b['clear']-a['clear']) if pref=='shortest' else (a['length']-b['length'])
        if secondary:return -1 if secondary<0 else 1
        if len(a['waypoints'])!=len(b['waypoints']):return -1 if len(a['waypoints'])<len(b['waypoints']) else 1
        return -1 if a['waypoints']<b['waypoints'] else 1 if a['waypoints']>b['waypoints'] else 0
    valid.sort(key=cmp_to_key(compare))
    routes=[]
    for i,r in enumerate(valid[:3],1):
        checks,_,_=validate_route(current,r['waypoints'])
        routes.append({'id':f'R{i}','rank':i,'waypoints':r['waypoints'],'length_m':round(r['length'],3),'min_clearance_m':round(r['clear'],3),'validation':{'status':'valid','checks':checks}})
    # Exact assignment tie band: stable pre-sort groups by primary within 1 mm.
    if len(routes)==3:status='ok';extra={}
    elif routes:status='partial';extra={'shortfall':{'kind':'budget_exhausted','code':'SEARCH_BUDGET_EXHAUSTED','reason':f"Found {len(routes)} distinct valid routes; the bounded search did not establish whether more exist."}}
    else:status='not_found';extra={'shortfall':{'kind':'budget_exhausted','code':'SEARCH_BUDGET_EXHAUSTED','reason':'No valid route was found within 12 attempts; infeasibility was not proven.'}}
    if routes:
        rec=routes[0]; explanation=f"{rec['id']} is the {pref}-ranked route among {len(routes)} distinct valid route(s): {rec['length_m']:.3f} m with {rec['min_clearance_m']:.3f} m minimum clearance."
    else:explanation=extra['shortfall']['reason']
    res=_result(current,request,status,pref,applied,routes,attempts,explanation,extra)
    if rejected:res['rejected_routes']=rejected[:20]
    res['trace']=trace
    return res,current
