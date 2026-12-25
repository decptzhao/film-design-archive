"""Static rounded-fold candidate for visual validation, based on approved UltraMax cut polygons.
All units in mm until Blender import. Previous animated candidate is unchanged.
"""
from pathlib import Path
import sys,json,math
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_box as B
OUT=Path(__file__).resolve().parent
R=.65  # estimated external fold radius, not a measured specimen
TH=.29 # visual paperboard thickness draft, not a measurement
N=14
EDGE_R=.07 # small real cut-edge roundover, not a thick plastic bevel
def hinges(row,col,origin):
    W,H,D=B.W,B.H,B.D
    res=[]
    if col==0 and row>=0:
        y0,y1=B.YS[row:row+2];sy=H/(y1-y0)
        if row>=1:res.append((1,(origin[1]-y0)*sy,-1))
        if row<=2:res.append((1,(origin[1]-y1)*sy,1))
        if row==1:res.extend([(0,-W/2,1),(0,W/2,-1)])
    if row==1 and col!=0:res.append((0,0,-1 if col==-1 else 1))
    return res
def clip(poly,axis,v,pos):
    # Polygon contains xy + uv. Interpolate everything at new edge vertices.
    inside=lambda p:(p[axis]-v)*pos>=-1e-9
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        aa,bb=inside(a),inside(b)
        if aa:out.append(a)
        if aa!=bb:out.append(a+(b-a)*(v-a[axis])/(b[axis]-a[axis]))
    return np.array(out)
def fold_surface(xy,hs,lo,hi,bow,free_end=0):
    # Actual quarter-circle crease, half of the bend on each adjacent sheet.
    x,y=xy;P=np.array([x,y,0.]);normal=np.array([0.,0.,1.])
    for ax,e,sgn in hs:
        d=(xy[ax]-e)*sgn
        if d>=R:continue
        # Source animated panels have a 0.004 mm numerical cutback at fold lines.
        # Map their end vertices to the same 45-degree point of the continuous outside radius,
        # with matching surface normals across the two halves. No exposed cut wall at a crease.
        f=np.clip((d-.004)/(R-.004),0,1);ang=(1-f)*math.pi/4
        P[ax]=e+sgn*R*(1-math.sin(ang))
        P[2]-=R*(1-math.cos(ang))
        normal[ax]=-sgn*math.tan(ang)
    # Small material bow, zero at rectangle edges; fade in away from continuous bend.
    uv=np.clip((np.array(xy)-lo)/np.maximum(hi-lo,1e-6),0,1)
    if all((xy[ax]-e)*sgn>=R for ax,e,sgn in hs):
        P[2]+=bow*math.sin(math.pi*uv[0])*math.sin(math.pi*uv[1])
        normal[0]-=bow*math.pi/(hi[0]-lo[0])*math.cos(math.pi*uv[0])*math.sin(math.pi*uv[1])
        normal[1]-=bow*math.pi/(hi[1]-lo[1])*math.sin(math.pi*uv[0])*math.cos(math.pi*uv[1])
    # Very slight outward curl at the free edge of the two outer closure flaps.
    # Localized to the last 3 mm; fades to zero at the top and bottom and nowhere
    # near the continuous scored crease. 0.045 mm is a visual, not measured, lift.
    if free_end:
        free_bound=hi[0] if free_end>0 else lo[0]
        d=free_end*(xy[0]-free_bound)+3.
        q=np.clip(d/3.,0,1);sy=np.sin(math.pi*uv[1])**2
        h=.045*q*q*(3-2*q)*sy
        P[2]+=h
        if 0<q<1:normal[0]-=.045*6*q*(1-q)*free_end/3*sy
        normal[1]-=.045*q*q*(3-2*q)*math.pi*np.sin(2*math.pi*uv[1])/(hi[1]-lo[1])
    normal/=np.linalg.norm(normal)
    return P,normal
def subdivide_tri(t,hs,lo,hi):
    parts=[t]
    for ax in [0,1]:
        for v in np.linspace(lo[ax],hi[ax],7)[1:-1]:
            out=[]
            for p in parts:
                for pos in [1,-1]:
                    q=clip(p,ax,v,pos)
                    if len(q)>=3 and abs(B.signed_area(q[:,:2]))>1e-10:out.append(q)
            parts=out
    for ax,e,sgn in hs:
        for s in np.linspace(0,R,N+1)[1:]:
            v=e+sgn*s;out=[]
            for p in parts:
                a=clip(p,ax,v,1);b=clip(p,ax,v,-1)
                for q in [a,b]:
                    if len(q)>=3 and abs(B.signed_area(q[:,:2]))>1e-10:out.append(q)
            parts=out
    return parts
def world(v,M):return (M[:3,:3]@v+M[:3,3]).tolist()
def wd(n,M):return (M[:3,:3]@n).tolist()
ts=B.transforms(1)
groups=[]
for i,spec in enumerate(B.spec):
    node=next(j for j,n in enumerate(B.nodes) if n['name']==spec['node'])
    orig=[p for p in B.parts if p[0]==node and p[1]==0][0]
    _,_,vv,ff,uv,_=orig
    poly=np.c_[vv[:,:2],uv]
    hs=hinges(spec['row'],spec['col'],spec['source_origin_px']);lo=poly[:,:2].min(0);hi=poly[:,:2].max(0);bow=0.0;free_end=spec['col'] if spec['row']==1 and spec['col']!=0 else 0
    M=ts[node]
    data={'name':spec['node'],'verts':[],'faces':[],'uv':[],'normals':[],'mat':[]}
    def add(points,uvs,ns,mat):
        vs=data['verts'];a=len(vs);vs.extend([world(v,M) for v in points])
        data['uv'].extend(uvs.tolist());data['normals'].extend([wd(v,M) for v in ns])
        # correct fan orientation. exterior polygon inherits previous face winding.
        for k in range(1,len(points)-1):
            if np.linalg.norm(np.cross(np.array(points[k])-points[0],np.array(points[k+1])-points[0]))<=1e-7:continue
            data['faces'].append([a,a+k,a+k+1]);data['mat'].append(mat)
    for f in ff:
        t=poly[f]
        for p in subdivide_tri(t,hs,lo,hi):
            if B.signed_area(p[:,:2])<0:p=p[::-1]
            outer=[];inner=[];norms=[]
            for row in p:
                v,n=fold_surface(row[:2],hs,lo,hi,bow,free_end);outer.append(v);inner.append(v-TH*n);norms.append(n)
            add(outer,p[:,2:],norms,0)
            add(inner[::-1],p[::-1,2:],[-n for n in norms[::-1]],1)
    seq=list(range(len(poly)))
    if B.signed_area(poly[:,:2])<0:seq=seq[::-1]
    # Build the real cut-edge cross section separately from the crease.
    # The outer quarter round begins tangentially at the printed surface;
    # inner quarter round finishes at the inside sheet. Only the short core
    # band between those rounds is exposed fibre. Existing cut clearance
    # accommodates this tiny extension, so the actual folds stay continuous.
    edges=list(zip(seq,seq[1:]+seq[:1]))
    cut=[not any(abs((poly[a,ax]-e)*sgn)<.015 and abs((poly[b,ax]-e)*sgn)<.015 for ax,e,sgn in hs) for a,b in edges]
    outward=[]
    for a,b in edges:
        t=poly[b,:2]-poly[a,:2];t=t/max(np.linalg.norm(t),1e-9)
        outward.append(np.array([t[1],-t[0]]))
    # Shared corner mitres: adjacent cut segments meet at one rounded profile.
    def edge_out(k,endpoint):
        other=(k-1)%len(edges) if endpoint==0 else (k+1)%len(edges)
        a=outward[k]
        if cut[other]:
            u=a+outward[other];length=np.linalg.norm(u)
            if length>1e-5:
                u/=length;return u/max(.68,np.dot(u,a))
        return a
    uv_aff=np.linalg.lstsq(np.c_[poly[:,:2],np.ones(len(poly))],poly[:,2:],rcond=None)[0]
    def make_profile(row,o):
        U,n=fold_surface(row[:2],hs,lo,hi,bow,free_end)
        out=np.r_[o,0.];out-=n*np.dot(n,out)
        mag=np.linalg.norm(out);on=out/max(mag,1e-9)
        # Outline extension is at most 0.10 mm. UV remains on the inside of
        # approved print; prevents sampling the white scan area outside the cut.
        safe_uv=row[2:]-np.r_[o*.10,0.]@uv_aff
        def point(theta,inside=False):
            a=theta*math.pi/2
            pos=U+EDGE_R*math.sin(a)*out - (TH-EDGE_R*(1-math.cos(a)) if inside else EDGE_R*(1-math.cos(a)))*n
            no=on*math.sin(a)+(-n if inside else n)*math.cos(a);no/=np.linalg.norm(no)
            uv=row[2:]*(1-theta)+safe_uv*theta
            return pos,no,uv
        return point
    for k,(a,b) in enumerate(edges):
        if not cut[k]:continue
        A,Z=poly[a],poly[b];tt=[0.,1.]
        # Match all crease strips and face subdivision intersections so the
        # free edge follows the face without T-junction openings.
        for ax in [0,1]:
            for x in np.linspace(lo[ax],hi[ax],7)[1:-1]:
                if abs(Z[ax]-A[ax])>1e-9:
                    t=(x-A[ax])/(Z[ax]-A[ax])
                    if 1e-7<t<1-1e-7:tt.append(t)
        for ax,e,sgn in hs:
            for d in np.linspace(0,R,N+1)[1:]:
                x=e+sgn*d
                if abs(Z[ax]-A[ax])>1e-9:
                    t=(x-A[ax])/(Z[ax]-A[ax])
                    if 1e-7<t<1-1e-7:tt.append(t)
        tt=sorted(set(round(t,10) for t in tt))
        def profile(t):
            o=edge_out(k,0) if t<1e-8 else edge_out(k,1) if t>1-1e-8 else outward[k]
            return make_profile(A+(Z-A)*t,o)
        def strip(a,b,c,d,mat):
            ps,ns,uvs=zip(a,b,c,d);add(ps,np.array(uvs),ns,mat)
        for aa,bb in zip(tt,tt[1:]):
            U,V=profile(aa),profile(bb)
            angles=np.linspace(0,1,7)
            for a0,a1 in zip(angles,angles[1:]):
                strip(U(a0),U(a1),V(a1),V(a0),0 if a1<=2/3+1e-8 else 2)
                strip(U(a1,True),U(a0,True),V(a0,True),V(a1,True),1 if a1<=2/3+1e-8 else 2)
            strip(U(1),U(1,True),V(1,True),V(1),2)
    groups.append(data)
# Weld identical vertices (including UV + normal + material) to remove custom-normal discontinuities.
for g in groups:
    seen={};vs=[];uv=[];ns=[];fs=[];ms=[]
    for f,mat in zip(g['faces'],g['mat']):
        dst=[]
        for i in f:
            key=tuple(round(x,6) for x in g['verts'][i])+tuple(round(x,7) for x in g['uv'][i])+tuple(round(x,6) for x in g['normals'][i])+(mat,)
            k=seen.get(key)
            if k is None:
                k=len(vs);seen[key]=k;vs.append(g['verts'][i]);uv.append(g['uv'][i]);ns.append(g['normals'][i])
            dst.append(k)
        if len(set(dst))==3:fs.append(dst);ms.append(mat)
    g.update(verts=vs,uv=uv,normals=ns,faces=fs,mat=ms)
# Flat scene geometry centered in Blender X/Y/Z with UP=former Y, front=former Z.
# Change basis with proper determinant; place bottom exactly at z=0 for contact shadows.
def convert(v):return [v[0],-v[2],v[1]]
for g in groups:
    g['verts']=[convert(v) for v in g['verts']];g['normals']=[convert(n) for n in g['normals']]
allv=np.concatenate([np.array(g['verts']) for g in groups])
center=(allv.min(0)+allv.max(0))/2;center[2]=allv.min(0)[2]
for g in groups:g['verts']=((np.array(g['verts'])-center)/1000).tolist()
result={'radius_mm':R,'paper_thickness_mm':TH,'dimensions_status':'visual estimates, not measured','crease_endpoint_join':'exact midpoint snap on continuous fold, relief at cut corners','outer_flap_free_edge_lift_mm':.045,'cut_edge_roundover_mm':EDGE_R,'mesh_groups':groups,'bounds_mm':(allv.max(0)-allv.min(0)).tolist()}
(OUT/'rounded-carton.json').write_text(json.dumps(result,separators=(',',':')))
print(len(groups),'panels',sum(len(g['faces']) for g in groups),'triangles',result['bounds_mm'])
