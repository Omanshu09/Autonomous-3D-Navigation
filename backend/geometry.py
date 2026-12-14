from __future__ import annotations
import math
from typing import Sequence

EPS = 1e-6

def distance(a: Sequence[float], b: Sequence[float]) -> float:
    return math.dist(a, b)

def point_box_distance(p, box) -> float:
    return math.sqrt(sum(max(box['min'][i]-p[i], 0.0, p[i]-box['max'][i])**2 for i in range(3)))

def segment_box_distance(a, b, box) -> float:
    """Exact minimum distance, using the piecewise quadratic distance over t in [0,1]."""
    d=[b[i]-a[i] for i in range(3)]
    cuts={0.0,1.0}
    for i in range(3):
        if d[i] != 0:
            for edge in (box['min'][i],box['max'][i]):
                t=(edge-a[i])/d[i]
                if 0<t<1: cuts.add(t)
    cuts=sorted(cuts); best=float('inf')
    for lo,hi in zip(cuts,cuts[1:]):
        mid=(lo+hi)/2; aa=bb=0.0
        for i in range(3):
            v=a[i]+mid*d[i]
            edge=box['min'][i] if v<box['min'][i] else box['max'][i] if v>box['max'][i] else None
            if edge is not None:
                aa+=d[i]*d[i]; bb+=d[i]*(a[i]-edge)
        t=max(lo,min(hi,-bb/aa if aa else lo))
        for q in (lo,hi,t):
            best=min(best,point_box_distance([a[i]+q*d[i] for i in range(3)],box))
    return min(best,point_box_distance(a,box))

def route_metrics(points, obstacles):
    length=sum(distance(a,b) for a,b in zip(points,points[1:]))
    # The result schema requires a finite number; the empty-obstacle convention is zero.
    clearance=min((segment_box_distance(a,b,o) for a,b in zip(points,points[1:]) for o in obstacles),default=0.0)
    return length,clearance

def validate_route(scene, points):
    checks={'obstacle_clearance':True,'bounds':True,'altitude':True,'distance':True}
    if not isinstance(points,list) or not 2<=len(points)<=30 or points[0]!=scene['start'] or points[-1]!=scene['goal']:
        checks['bounds']=False
        return checks,math.inf,0.0
    for p in points:
        if len(p)!=3 or not all(math.isfinite(float(v)) for v in p):
            checks['bounds']=False; continue
        if any(p[i]<scene['bounds']['min'][i]-EPS or p[i]>scene['bounds']['max'][i]+EPS for i in range(3)): checks['bounds']=False
        if p[2]>scene['max_altitude']+EPS: checks['altitude']=False
    length,clearance=route_metrics(points,scene['obstacles'])
    if scene['obstacles'] and clearance+EPS<scene['clearance']: checks['obstacle_clearance']=False
    if length>scene['max_distance']+EPS: checks['distance']=False
    return checks,length,clearance

def sample_route(points, step=0.02):
    out=[]
    for a,b in zip(points,points[1:]):
        n=max(1,math.ceil(distance(a,b)/step))
        out.extend([[a[i]+(b[i]-a[i])*k/n for i in range(3)] for k in range(n)])
    out.append(points[-1]); return out

def routes_distinct(a,b):
    aa,bb=sample_route(a),sample_route(b)
    return (any(min(distance(p,q) for q in bb)>=1.5-EPS for p in aa) and
            any(min(distance(p,q) for q in aa)>=1.5-EPS for p in bb))
