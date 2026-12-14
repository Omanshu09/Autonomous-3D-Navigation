"""Deterministic tools exposed to the agent. LLM output never certifies geometry."""
from .geometry import validate_route, route_metrics, routes_distinct
from .route_generator import generate_candidates
from .orchestrator import proven_infeasibility

TOOL_NAMES=('inspect_constraints','update_constraints','resolve_scene','generate_candidates','validate_routes','calculate_metrics','check_diversity','rank_routes','check_infeasibility')
def dispatch(name,args,scene,state=None):
    if name=='inspect_constraints':return {k:scene[k] for k in ('id','bounds','start','goal','max_altitude','max_distance','clearance','preference','obstacles')}
    if name=='generate_candidates':return generate_candidates(scene,int(args.get('strategy',0)))
    if name=='validate_routes':return [{'waypoints':w,'checks':validate_route(scene,w)[0]} for w in args['routes']]
    if name=='calculate_metrics':return [{'waypoints':w,'length_m':route_metrics(w,scene['obstacles'])[0],'min_clearance_m':route_metrics(w,scene['obstacles'])[1]} for w in args['routes']]
    if name=='check_diversity':return {'distinct':routes_distinct(args['route_a'],args['route_b'])}
    if name=='check_infeasibility':return proven_infeasibility(scene)
    if name=='rank_routes':
        pref=args.get('preference',scene.get('preference','shortest'))
        return sorted(args['routes'],key=lambda r:(r['length_m'],-r['min_clearance_m'],len(r['waypoints']),r['waypoints']) if pref=='shortest' else (-r['min_clearance_m'],r['length_m'],len(r['waypoints']),r['waypoints']))
    if name in ('update_constraints','resolve_scene'):return state or scene
    raise ValueError(f'Unknown tool: {name}')
