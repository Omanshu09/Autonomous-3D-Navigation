import json, sys
from pathlib import Path
from types import SimpleNamespace
import pytest
from jsonschema import Draft202012Validator
from fastapi.testclient import TestClient
from backend.geometry import segment_box_distance, validate_route, routes_distinct
from backend.agent import AgentClient
from backend.orchestrator import ROOT, navigate
from backend.api import app
from backend.navagent import main as cli_main

SCHEMA=json.loads((ROOT/'schema'/'result.schema.json').read_text(encoding='utf-8'))
def scene(name):return json.loads((ROOT/'datasets'/f'case_{name}.json').read_text(encoding='utf-8'))
def test_case_a_produces_three_schema_valid_routes():
    result,_=navigate(scene('a'),'Find three routes and recommend the shortest.',client=AgentClient(stub=True))
    Draft202012Validator(SCHEMA).validate(result)
    assert result['status']=='ok' and len(result['routes'])==3 and result['routes'][0]['rank']==1
def test_arbitrary_clear_scene_keeps_direct_valid_route():
    s=scene('a');s['obstacles']=[]
    result,_=navigate(s,'Find a route.',client=AgentClient(stub=True))
    assert result['routes'] and result['routes'][0]['length_m']==8.0
def test_invalid_route_is_rejected():
    s=scene('a'); checks,_,_=validate_route(s,[s['start'],s['goal']])
    assert not checks['obstacle_clearance']
def test_case_c_proof():
    result,_=navigate(scene('c'),'Find a route.',client=AgentClient(stub=True))
    assert result['status']=='infeasible' and result['shortfall']['code']=='WALL_SEPARATES_START_GOAL'
def test_malformed_request():
    with pytest.raises(ValueError):navigate(scene('a'),'   ')
def test_malformed_cli_writes_schema_valid_error(tmp_path):
    output=tmp_path/'malformed.json'
    code=cli_main(['--scene',str(tmp_path/'missing.json'),'--request','Find a route.','--out',str(output),'--stub-llm'])
    result=json.loads(output.read_text())
    Draft202012Validator(SCHEMA).validate(result)
    assert code==0 and result['status']=='error' and result['error']['code']=='MALFORMED_INPUT'
def test_tool_selection_retries_are_bounded(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER','openai');monkeypatch.setenv('LLM_MODEL','test-model');monkeypatch.setenv('OPENAI_API_KEY','offline')
    class Completion:
        calls=0
        def create(self,**kwargs):self.calls+=1;raise RuntimeError('temporary tool failure')
    completion=Completion();fake=SimpleNamespace(OpenAI=lambda **kwargs:SimpleNamespace(chat=SimpleNamespace(completions=completion)))
    monkeypatch.setitem(sys.modules,'openai',fake)
    with pytest.raises(RuntimeError,match='after 3 tries'):AgentClient().select_action('x',['generate_candidates'])
    assert completion.calls==3
def test_session_retains_updates_and_case_b():
    first,_=navigate(scene('a'),'Find three routes.',client=AgentClient(stub=True))
    state={'scene':scene('a'),'last_result':first}
    second,updated=navigate(scene('a'),'Use case B obstacles and limit altitude to 4 m.',state,AgentClient(stub=True))
    assert updated['id']=='B' and updated['max_altitude']==4 and updated['start']==scene('a')['start']
    third,updated2=navigate(scene('a'),'Now find the route with the greatest clearance among feasible routes.',{'scene':updated},AgentClient(stub=True))
    assert updated2['id']=='B' and updated2['max_altitude']==4 and updated2['obstacles']==scene('b')['obstacles'] and third['preference']=='clearance'
def test_route_diversity_uses_sampled_paths():
    a=[[0,0,0],[2,0,0]];b=[[0,2,0],[2,2,0]];c=[[0,0.2,0],[1,0.2,0],[1,0,0],[2,0,0]]
    assert routes_distinct(a,b) and not routes_distinct(a,c)
def test_ranking_uses_computed_metrics():
    result,_=navigate(scene('a'),'Find three routes and recommend the shortest.',client=AgentClient(stub=True))
    assert result['routes'][0]['length_m']==min(r['length_m'] for r in result['routes'])
def test_schema_validation():
    result,_=navigate(scene('a'),'Find three routes.',client=AgentClient(stub=True));Draft202012Validator(SCHEMA).validate(result)
def test_segment_box_clearance_and_tolerance():
    box={'min':[0,0,0],'max':[1,1,1]}
    assert segment_box_distance([-1,2,0.5],[2,2,0.5],box)==pytest.approx(1)
    s=scene('a');s['clearance']=0.5
    checks,_,_=validate_route(s,[[1,2.5,0],[3,2.5,0],[7,2.5,0],[9,2.5,0]])
    assert checks['obstacle_clearance']
def test_api_health_scenes_and_navigation(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER','stub')
    with TestClient(app) as c:
        assert c.get('/health').status_code==200
        assert len(c.get('/api/scenes').json())==3
        assert c.get('/api/scenes/A').json()['id']=='A'
        sid=c.post('/api/session',json={'scene_id':'A'}).json()['session_id']
        # API defaults to configured provider; set LLM_PROVIDER=stub for this documented offline command.
        response=c.post('/api/navigate',json={'scene_id':'A','request':'Find three routes and recommend the shortest.','session_id':sid})
        assert response.status_code==200
        payload=response.json()
        assert c.get(f'/api/session/{sid}').status_code==200
        assert c.get(f"/api/results/{payload['result_id']}").json()['status']=='ok'
        assert c.delete(f'/api/session/{sid}').json()['deleted'] is True
