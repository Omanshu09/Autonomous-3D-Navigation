from __future__ import annotations
def generate_candidates(scene, strategy=0):
    """Construct detours from obstacle cross sections and clearance offsets."""
    s,g=scene['start'],scene['goal']; obs=scene['obstacles']; bounds=scene['bounds']; c=scene['clearance']
    result=[]
    direct=[s,g]
    result.append(direct)
    margins=[0.02,0.35,0.8,1.6,2.4,3.2,4.0,5.0,6.0,7.0,8.0,9.0]
    margin=margins[strategy%len(margins)]
    # A lateral corridor must clear every obstacle intersecting the straight start-goal span.
    travel_axis=max(range(3),key=lambda i:abs(g[i]-s[i]))
    for axis in (1,0):
        if axis==travel_axis:continue
        other=[i for i in range(3) if i!=axis]
        for sign in (-1,1):
            faces=[]
            for o in obs:
                if all(max(min(s[i],g[i]),o['min'][i])<=min(max(s[i],g[i]),o['max'][i]) for i in other):
                    faces.append(o['min'][axis] if sign<0 else o['max'][axis])
            if not faces: continue
            base=min(faces)-c if sign<0 else max(faces)+c
            corridor=base-margin if sign<0 else base+margin
            if corridor<bounds['min'][axis]+1e-8 or corridor>bounds['max'][axis]-1e-8: continue
            # Position waypoint pairs just before/after the union of obstacle projections.
            xaxis=travel_axis
            before=min((o['min'][xaxis] for o in obs),default=s[xaxis])-c-margin
            after=max((o['max'][xaxis] for o in obs),default=g[xaxis])+c+margin
            p=[s[i] for i in range(3)]; q=[g[i] for i in range(3)]
            p[axis]=q[axis]=corridor
            p[xaxis]=min(max(before,bounds['min'][xaxis]),bounds['max'][xaxis])
            q[xaxis]=min(max(after,bounds['min'][xaxis]),bounds['max'][xaxis])
            cand=[s,p,q,g]
            result.append(cand)
    # Above-obstacle detours when altitude and bounds permit.
    top=max((o['max'][2] for o in obs),default=0)+c+margin
    if top<=min(scene['max_altitude'],bounds['max'][2])+1e-8:
        xmin=min((o['min'][0] for o in obs),default=s[0])-c-margin
        xmax=max((o['max'][0] for o in obs),default=g[0])+c+margin
        p=[min(max(xmin,bounds['min'][0]),bounds['max'][0]),s[1],top]
        q=[min(max(xmax,bounds['min'][0]),bounds['max'][0]),g[1],top]
        cand=[s,p,q,g]
        result.append(cand)
    # Remove repeated points and exact duplicate candidates.
    unique=[]
    for candidate in result:
        compact=[candidate[0]]
        for p in candidate[1:]:
            if p!=compact[-1]: compact.append(p)
        if compact not in unique: unique.append(compact)
    return unique
