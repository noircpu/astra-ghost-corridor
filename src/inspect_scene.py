"""Render diagnostic-only CPU approximations of the Vork scene when Metal is unavailable."""
import ctypes as ct,json,sys,subprocess
from pathlib import Path
from math import *
import numpy as np
from PIL import Image
root=Path('scene')
scene=json.loads((root/'study.json').read_text())
state=json.loads(Path('notes/state.json').read_text())
lib=ct.CDLL('src/inspect.dylib')
P=ct.c_void_p;I=ct.c_int
lib.loadset.argtypes=[P,P,I,P];lib.draw.argtypes=[P,P,I,P,I,P,I,I,I,P]
def read(b):
    return np.fromfile(root/b['file'],offset=b['offset'],count=b['count']*3,dtype='f4').reshape(-1,3) if b['type']=='vec3' else np.fromfile(root/b['file'],offset=b['offset'],count=b['count'],dtype='i4').reshape(-1,3)
materials=list(scene['materials'])
ms=[]
for n in materials:
    a=scene['materials'][n].get('inputs',{})
    ms.append([*a.get('tint',a.get('base_color',[.4]*3)),a.get('rough',a.get('specular_roughness',.47)),a.get('base_metalness',0),a.get('kind',int(n[-1])+9 if n.startswith('bank') else -1)])
ms=np.array(ms,'f4')
def shape(g):
    if 'std' not in g:
        return read(g['attributes']['POSITION']),read(g['attributes']['NORMAL']),read(g['indices'])
    if g['std']=='box':
        v=[];n=[];t=[]
        for i in range(3):
            for j in [-1,1]:
                k=len(v)
                for a,b in [(-1,-1),(1,-1),(-1,1),(1,1)]:
                    v.append(np.roll([j,a,b],i));n.append(np.roll([j,0,0],i))
                t.extend([[k,k+1,k+2],[k+2,k+1,k+3]])
        return np.array(v)*g['size']*.5,np.array(n),np.array(t)
    v=[];n=[];t=[];s=g['segments'];m=g.get('rings',1)
    for j in range(m+1):
        y=j/m
        for i in range(s):
            k=len(v);a=tau*i/s
            q=np.array([sin(a),0,cos(a)])
            if m==1:
                v.append(q*g['radius']+[0,(y-.5)*g['height'],0]);n.append(q)
            else:
                p=q*sin(pi*y)+[0,-cos(pi*y),0];v.append(p);n.append(p)
            l=k+1 if i+1<s else k-i
            if j<m:t.extend([[k,l,k+s],[l+s,l,k+s]])
    return np.array(v),np.array(n),np.array(t)
def mat(n):
    x,y,z=n.get('rotation',{}).get('euler',[0,0,0]);r=np.eye(4)
    for a,i in [(x,0),(y,1),(z,2)]:
        r[:3,:3]=np.roll(np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]]),(i,i),axis=(0,1))@r[:3,:3]
    r[:3,:3]*=n.get('scale',[1]*3);r[:3,3]=n.get('translation',[0]*3)
    return r
groups={n:[] for n in ['static','Patient','Nape','Visitor']}
def visit(n,T,group):
    if n['name'] in groups:group=n['name'];T=np.eye(4)
    else:T=T@mat(n)
    if n['type']=='mesh' and n['materials'][0]!='draught':
        g=n['geometry'];g=scene['geometry'][g] if isinstance(g,str) else g
        v,norm,t=shape(g);m=materials.index(n['materials'][0])
        morph=[(read(b['POSITION']),state['nodes.'+n['name']+'.morph_weights.'+mode]) for mode,b in g.get('morphs',{}).items()]
        groups[group].append((v,norm,np.c_[t,np.full(len(t),m)],T,morph))
    for child in n.get('children',[]):visit(child,T,group)
for n in scene['nodes']:visit(n,np.eye(4),'static')
def assemble(names,f):
    verts=[];tris=[];offset=0
    for name in names:
        parent=np.array(state[name][f]).reshape(4,4).T if f>=0 else np.eye(4)
        for v,n,t,local,morphs in groups[name]:
            T=parent@local;p=v
            for delta,weights in morphs:p=p+delta*weights[f][0]
            verts.append(np.c_[p@T[:3,:3].T+T[:3,3],n@np.linalg.inv(T[:3,:3]),v])
            tris.append(t+[offset,offset,offset,0]);offset+=len(v)
    return (np.ascontiguousarray(np.concatenate(verts),'f4'),np.ascontiguousarray(np.concatenate(tris),'i4')) if verts else (np.empty(1),np.empty((0,4)))
static,st=assemble(['static'],-1)
lib.loadset(static.ctypes.data,st.ctypes.data,len(st),ms.ctypes.data)
def frame(f,w,spp):
    h=w*9//16
    light=np.array([state[f'nodes.L{i}.energy'][f][0] for i in range(1,8)],'f4')
    camera=np.ascontiguousarray(np.array(state['Lens'][f],'f4').reshape(4,4)[:,:3])
    im=np.zeros((h,w,3),'u1')
    if light.max()>0:
        names=['Patient','Nape'] if state['nodes.Patient.visible'][f][0] else ['Visitor'] if state['nodes.Visitor.visible'][f][0] else []
        v,t=assemble(names,f)
        lib.draw(v.ctypes.data,t.ctypes.data,len(t),light.ctypes.data,f,camera.ctypes.data,w,h,spp,im.ctypes.data)
    return im
if sys.argv[1]=='stills':
    for f in (list(map(int,sys.argv[3:])) or [214,136,12,100,180]):
        im=frame(f,960,int(sys.argv[2]))
        Image.fromarray(im).save('keyframes/%03d.png'%f)
        print(f,np.percentile(im.mean(2),[0,5,10,25,50,75,90,99,99.9,100]),flush=True)
else:
    with subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','320x180','-r','24','-i','-','-an','-c:v','libx264','-crf','12','-pix_fmt','yuv420p','-metadata','comment=CPU diagnostic approximation of Vork scene','notes/proxy.mp4'],stdin=subprocess.PIPE) as enc:
        for f in range(240):
            enc.stdin.write(frame(f,320,int(sys.argv[2])).tobytes())
            if f%24==0:print(f,flush=True)
        enc.stdin.close();assert enc.wait()==0
