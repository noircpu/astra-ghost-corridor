"""Query Vork's evaluated scene state, including each side of each exposure."""
from pathlib import Path
import subprocess,json,numpy as np
def ask(q):
    return json.loads(subprocess.check_output(['vork','ask','scene/study.json','-'],input=json.dumps(q).encode()))
if __name__=='__main__':
    when=[(2*f+j*.5)/48 for f in range(240) for j in (-1,0,1)]
    paths=['nodes.L%d.energy'%i for i in range(1,8)]+['nodes.Patient.visible','nodes.Visitor.visible','nodes.Gown.morph_weights.drift','nodes.Curtain.morph_weights.drift','nodes.Curtain.morph_weights.gravity','materials.lens35.inputs.aperture_fstop']+['materials.bank%d.inputs.emission_luminance'%i for i in range(1,8)]
    matrices=['Lens','Patient','Nape','Visitor','Eye','Plane']
    queries={p:dict(field=p,at=when) for p in paths}
    queries.update({p:dict(node=p,read='transform',at=when) for p in matrices})
    result=dict(zip(queries,ask(list(queries.values()))))
    data={k:np.array(v).reshape((240,3,-1)) for k,v in result.items()}
    for k,v in data.items():
        if k not in ['Lens','nodes.Gown.morph_weights.drift','nodes.Curtain.morph_weights.drift']:
            assert np.allclose(v[:,0],v[:,2]), k
    centers={k:v[:,1,:].tolist() for k,v in data.items()}
    Path('notes/state.json').write_text(json.dumps(centers))
    for f in range(240):
        def val(k):return centers[k][f][0]
        for i,t in enumerate([152,120,106,92,77,58,36],1):
            expected=1 if f<t else [.2,.85,.1,.55,0][min(4,f-t)]
            if i==1:expected=1 if f<152 or 168<=f<198 else 1.6 if 212<=f<224 else 0
            eps=.05 if 168<=f<198 else .04 if 212<=f<224 else .02
            got=val(f'nodes.L{i}.energy')/2.85
            assert abs(got-expected)<=eps*expected+1e-6,(i,f,got)
            assert abs(got-val(f'materials.bank{i}.inputs.emission_luminance')/6.8)<1e-5
        assert val('nodes.Patient.visible')==(f<152) and val('nodes.Visitor.visible')==(212<=f<224)
        x,d=next((x,d) for k,x,d in [(124,0,3.8),(110,0,5.6),(96,0,8.8),(81,0,12),(62,.15,15.2),(40,-.2,18.6),(0,-.35,21)] if f>=k)
        assert np.allclose(centers['Patient'][f][12:15],[x,0,-d])
        if f>=167:assert np.allclose(centers['Lens'][f][12:15],[0,1.52,-1.6])
        if 212<=f<224:
            assert abs(centers['Plane'][f][14]-centers['Eye'][f][14])<1e-5
            assert val('materials.lens35.inputs.aperture_fstop')==5.6
    boxes=ask([dict(node=n,read='screen',at=[f/24 for f in (12,100,136,180,212,214,223)]) for n in ('Patient','Visitor','Eye')])
    Path('notes/projections.json').write_text(json.dumps(boxes,indent=1))
    print('240 exposure centres and both shutter edges passed',boxes[2][5])
