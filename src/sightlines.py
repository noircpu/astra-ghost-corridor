"""Use Vork's own CPU ray queries to check the near eye and the L1 reflection path."""
import json,sys
from pathlib import Path
import numpy as np
from evaluate import ask
state=json.loads(Path('notes/state.json').read_text())
rays=[]
def unit(v):return v/np.linalg.norm(v)
alternate="offset" in sys.argv
for f in (range(219,223) if alternate else range(212,224)):
    T=np.array(state['Eye'][f]).reshape(4,4).T
    cam=np.array(state['Lens'][f][12:15])
    eye=T[:3,3]
    rays.append(dict(ray=dict(origin=cam.tolist(),direction=unit(eye-cam).tolist(),max_distance=.42),at=f/24))
    # Mirror law on the bulging patch. Iterate to the surface normal bisecting
    # the directions to the camera and a point near the middle of the diffuser.
    light=np.array([.063,2.7475,-.74] if alternate else [0,2.7475,-1.])
    xy=np.array([-.0007,.006])
    for i in range(16):
        rr=xy@xy
        z=np.sqrt(.0168**2-rr)-.0168+.00052*(np.exp(-rr/.000031)-1)
        p=(T@np.array([*xy,z,1]))[:3]
        normal=T[:3,:3].T@unit(unit(cam-p)+unit(light-p))
        xy=(normal[:2]/normal[2])/(1/np.sqrt(.0168**2-rr)+.00104/.000031*np.exp(-rr/.000031))
    rays.append(dict(ray=dict(origin=cam.tolist(),direction=unit(p-cam).tolist(),max_distance=.42),at=f/24))
    rays.append(dict(ray=dict(origin=(p+.00007*unit(light-p)).tolist(),direction=unit(light-p).tolist(),max_distance=2),at=f/24))
hits=ask(rays)
Path('notes/offset.json' if alternate else 'notes/sightlines.json').write_text(json.dumps(hits,indent=1))
for i in range(len(hits)//3):print(i+(219 if alternate else 212),[h['node'] if h else '-' for h in hits[3*i:3*i+3]])
