from pathlib import Path
import json, numpy as np
P=Path(__file__).resolve().parent
d=json.loads((P/'rounded-carton.json').read_text()); groups={g['name']:g for g in d['mesh_groups']}
qa={'status':'PASS for limited static geometric checks','limitations':['Nominal visual dimensions, not a measured physical specimen.','Continuous folds checked in section away from three-way corner cut reliefs.','Not a global collision proof or opening animation test.'],'dimensions_mm':d['bounds_mm'],'panel_count':len(groups),'triangle_count':0,'geometry':[],'crease_joins':[]}
for g in groups.values():
 v=np.array(g['verts'])*1000; n=np.array(g['normals']); f=np.array(g['faces']); a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
 assert np.isfinite(v).all() and np.isfinite(n).all() and np.min(a)>1e-9
 assert np.max(np.abs(np.linalg.norm(n,axis=1)-1))<1e-4
 qa['triangle_count']+=len(f)
 qa['geometry'].append({'panel':g['name'],'triangles':len(f),'min_triangle_area_mm2':float(a.min())})
radius=d['radius_mm'];delta=radius*(1-2**-.5)
for a,b,ax1,ax2,e1,e2,sgn1,sgn2 in [('Front / hero print','Top / multilingual',1,2,-16,32,1,-1),('Front / hero print','Front / right wing',1,0,-16,24,1,-1),('Front / hero print','Front / left wing',1,0,-16,-24,1,1),('Front / hero print','Bottom / manufacturer copy',1,2,-16,0,1,1),('Back / product code','Bottom / manufacturer copy',1,2,16,0,-1,1)]:
 p=np.array([e1+sgn1*delta,e2+sgn2*delta]); q=[]
 for g in [groups[a],groups[b]]:
  v=np.array(g['verts'])*1000;n=np.array(g['normals']); normal=(n[:,ax1]*-sgn1>.65)&(n[:,ax2]*-sgn2>.65)
  err=np.linalg.norm(v[:,[ax1,ax2]]-p,axis=1); mask=normal&(err<.001)
  assert mask.sum()>=3
  q.append({'panel':g['name'],'midpoint_samples':int(mask.sum()),'max_error_mm':float(err[mask].max()),'min_normal_component':float(np.min(abs(n[mask][:,[ax1,ax2]])))})
 qa['crease_joins'].append({'panels':[a,b],'section':q})
g=groups['Front / hero print'];v=np.array(g['verts'])*1000
mask=(abs(v[:,0])<20)&(v[:,2]>1)&(v[:,2]<31)
y=v[mask,1];outer=y.min();inner=y.max()
assert abs(outer+16)<1e-5 and abs(inner-(-16+d['paper_thickness_mm']))<1e-5
qa['front_flat_paperboard_measured_in_mesh_mm']=float(inner-outer)
(P/'geometry-qa.json').write_text(json.dumps(qa,indent=2))
print(qa['status'],qa['triangle_count'],'triangles; five section joins and',round(inner-outer,3),'mm board')
