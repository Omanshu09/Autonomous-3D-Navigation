"""Verify generated public scenario outputs against the supplied schema and geometry."""
import json
from pathlib import Path
import sys
from jsonschema import Draft202012Validator
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.geometry import validate_route, routes_distinct
from backend.orchestrator import ROOT

schema=json.loads((ROOT/'schema'/'result.schema.json').read_text(encoding='utf-8'))
validator=Draft202012Validator(schema)
expected={'result_A.json':(1,'ok',3),'result_B.json':(12,'partial',2),'result_B_clearance.json':(12,'partial',2),'result_C.json':(0,'infeasible',0)}
for filename,(attempts,status,count) in expected.items():
    result=json.loads((ROOT/'results'/filename).read_text(encoding='utf-8'));validator.validate(result)
    assert result['attempts']==attempts,(filename,result['attempts'])
    assert result['status']==status and len(result['routes'])==count
    for route in result['routes']:
        scene=json.loads((ROOT/'datasets'/f"case_{result['scene_id'].lower()}.json").read_text(encoding='utf-8'))
        if filename.startswith('result_B'):
            scene['obstacles']=json.loads((ROOT/'datasets'/'case_b.json').read_text())['obstacles'];scene['max_altitude']=4
        checks,length,clear=validate_route(scene,route['waypoints'])
        assert all(checks.values()) and all(route['validation']['checks'].values())
        assert round(length,3)==route['length_m'] and round(clear,3)==route['min_clearance_m']
    for i,a in enumerate(result['routes']):
        for b in result['routes'][i+1:]:assert routes_distinct(a['waypoints'],b['waypoints'])
    if result['routes']:assert result['recommended_route_id']==result['routes'][0]['id'] and result['routes'][0]['rank']==1
assert json.loads((ROOT/'results'/'result_B_clearance.json').read_text())['scene_id']=='B'
assert json.loads((ROOT/'results'/'result_B_clearance.json').read_text())['preference']=='clearance'
assert any('obstacle_clearance' in item['failed_checks'] for item in json.loads((ROOT/'results'/'result_A.json').read_text()).get('rejected_routes',[]))
assert json.loads((ROOT/'results'/'result_C.json').read_text())['shortfall']['code']=='WALL_SEPARATES_START_GOAL'
print('All four results match schema, attempts, route geometry, diversity, session, ranking and Case C proof.')
