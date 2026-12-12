"""Build the Vork scene from the project root. Coordinates below are native XYZ."""
import json,random,subprocess
from math import *
from pathlib import Path
import numpy as np
R=random.Random(1974)
U=R.uniform
S=Path('scene')
M={}; nodes=[]; tracks=[]; geo={}
B=(S/'shapes.bin').open('wb')
def put(a,kind='vec3'):
    data=np.array(a,dtype='<u4' if kind=='u32' else '<f4')
    b=dict(file='shapes.bin',offset=B.tell(),type=kind,count=len(data))
    B.write(data.tobytes())
    return b
def add(name,typ='node',parent=None,**kw):
    n=dict(name=name,type=typ,**kw)
    (nodes if parent is None else parent.setdefault('children',[])).append(n)
    return n
def track(path,keys,step=True):
    data=[[f'{2*f-1}/48' if step and f else f'{f}/24',val] for f,val in keys]
    tracks.append(dict(path=path,keys=data,interpolation='STEP' if step else 'LINEAR'))
def nt(n,k,keys,step=True):track(['nodes',n,k],keys,step)
def mt(n,k,keys):track(['materials',n,'inputs',k],keys)
def paint(name,c,r=.5,metal=0,kind=None,**kw):
    if isinstance(c,(int,float)): c=[c]*3
    if kind is not None:M[name]=dict(program='patina',inputs=dict(tint=c,rough=r,kind=kind))
    else:M[name]=dict(inputs=dict(base_color=c,specular_roughness=r,base_metalness=metal,**kw))
def mesh(m,g,p=(0,0,0),parent=None,name='',**kw):
    return add(name,'mesh',parent,geometry=g,materials=[m],translation=p,**kw)
def box(m,p,size,parent=None,name='',rot=None,**kw):
    if rot:kw.update(rotation=dict(euler=rot))
    return mesh(m,dict(std='box',size=size),p,parent,name,**kw)
geo['oval']=dict(std='sphere',radius=1,segments=32,rings=20)
def oval(m,p,s,parent=None,**kw):return mesh(m,'oval',p,parent,scale=s,**kw)
def rod(m,a,b,r,parent=None):
    v=np.array(b)-a
    return mesh(m,dict(std='cylinder',height=float(np.linalg.norm(v)),radius=r,segments=12),
                ((np.array(a)+b)/2).tolist(),parent,rotation=dict(euler=[atan2(hypot(v[0],v[2]),v[1]),atan2(v[0],v[2]),0]))
class Surface:
    def __init__(self):self.p=[]; self.i=[]
    def grid(self,n,m,fun,flip=False):
        k=len(self.p)
        for j in range(m+1):
            for i in range(n+1):
                self.p.append(fun(i/n,j/m))
                if i<n and j<m:
                    a=k+j*(n+1)+i;b=a+n+1
                    ix=[a,a+1,b,b,a+1,b+1];self.i.extend(ix[::-1] if flip else ix)
    def emit(self,mat,name,parent=None,sway=None,**kw):
        p=np.array(self.p);t=np.array(self.i).reshape((-1,3))
        f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
        normal=np.zeros_like(p,dtype=float)
        for a in t.T:np.add.at(normal,a,f)
        length=np.linalg.norm(normal,axis=1)
        normal[length<1e-15]=[0,0,1]
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        g=dict(attributes=dict(POSITION=put(p),NORMAL=put(normal)),indices=put(self.i,'u32'))
        if sway:
            delta=[sway(*q) for q in p]
            g['morphs']=dict(drift=dict(POSITION=put(delta)))
            kw['morph_weights']=dict(drift=0.)
            track(['nodes',name,'morph_weights','drift'],[(f,sin(tau*.313*f/24+(.88 if mat=='locks' else .14))) for f in range(154)],False)
        geo[name]=g
        return mesh(mat,name,parent=parent,name=name,**kw)
def dump():
    B.flush()
    scene=dict(version=2,geometry=geo,nodes=nodes,materials=M,programs={k:dict(file=k+'.slang') for k in ('stock','mist','patina')},
        animation=[dict(name='Exposure',tracks=tracks)],composition=dict(space='3d',view=dict(program='std/agx',inputs=dict(exposure=0.0)),compositor=[dict(material=dict(program='stock'))]),
        render=dict(camera='Lens',resolution=[1920,1080],fps=24,duration=10,motion_blur=dict(position='center',shutter=.5)))
    for file,res in [('corridor',[1920,1080]),('study',[960,540])]:
        scene['render']['resolution']=res
        (S/(file+'.json')).write_text(json.dumps(scene,indent=1)+'\n')
    B.close()
paint('lino',[.212,.255,.225],kind=0)
paint('ceramic',[.216,.329,.263],kind=1)
paint('paint',[.414,.436,.4],kind=2)
paint('linen',[.48,.474,.432],kind=3)
paint('cornea',.51,kind=4)
paint('orbit',[.395,.38,.355],kind=5)
paint('locks',[.018,.018,.017],kind=6)
paint('skin',[.35,.36,.338],.51)
paint('sole',[.186,.17,.14],.51)
paint('bronze',[.134,.098,.069],.36,.35)
paint('nickel',[.43,.486,.473],.26,.86)
paint('steel',[.203,.222,.215],.36,.78)
paint('trim',[.086,.123,.11],.38,.23)
paint('rubber',.022,.72)
paint('void',.01,1)
paint('enamel',[.132,.203,.184],.37,.17)
paint('paper',[.44,.414,.347],.82)
paint('fiber',.29,.87)
paint('ceiling',.365,.87)
paint('glass',.036,.16,transmission_weight=1,geometry_thin_walled=True)
paint('lid',[.18,.105,.087],.29)
paint('lash',.009,.4)
M['lens35']=dict(program='std/camera',inputs=dict(fit='horizontal',sensor_width=36,sensor_height=20.25,lens=35,use_dof=True,aperture_fstop=4,clip_start=.04))
add('Lens','camera',material='lens35',focus_object='Plane',translation=[0,1.52,0])
add('Plane',translation=[0,1.52,-21])
stops=[(0,-.35,21.),(40,-.2,18.6),(62,.15,15.2),(81,0,12.),(96,0,8.8),(110,0,5.6),(124,0,3.8)]
rush=[(212+j,1.92-.05*j/11) for j in range(12)]
nt('Plane','translation',[(f,[x,1.52,-d]) for f,x,d in stops+[(152,0,7)]]+[(f,[.03,1.52,-d]) for f,d in rush])
mt('lens35','aperture_fstop',[(0,4),(212,5.6)])
def dolly(f):
    return 1.6/143*(f*f/48 if f<24 else f-12 if f<144 else 143-(167-f)**2/48)
nt('Lens','translation',[(f,[0,1.52,-dolly(f)]) for f in range(168)],False)
phases=[[U(0,tau) for j in range(3)] for i in range(3)]
ang=[(167,dict(euler=[0,0,0]))]
for f in range(168,212):
    ang.append((f,dict(euler=[radians(sum(a*sin(tau*w*f/24+p) for a,w,p in zip((.12,.074,.046),(1.7,4.3,7.1),phase))) for phase in phases])))
# Keep the recoil onset outside both neighbouring exposures.
ang.append((212,dict(euler=[radians(1.2),0,radians(-1.5)])))
for i in range(1,13):
    k=radians(exp(-.35*i))
    ang.append((212+i,dict(euler=[1.2*k,0,-1.5*k])))
nt('Lens','rotation',ang,False)
curve=tracks[-1]['keys']
curve.insert(45,['845/96',curve[44][1]])
curve.insert(46,['847/96',curve[46][1]])
add('Night','light',shape='environment',color=[0,0,0],energy=0.)
cold=[.76,1.,.91]
for i,start in enumerate((152,120,106,92,77,58,36)):
    d=1+3.2*i;name='L'+str(1+i)
    add(name,'light',shape='rectangle',size=.25,size_y=1.15,rotation=dict(euler=[-pi/2,0,0]),translation=[0,2.743,-d],energy=3.,color=cold,visible_camera=False,visible_glossy=False)
    box('steel',(0,2.78,-d),(.324,.05,1.228))
    box('rubber',(0,2.754,-d),(.285,.009,1.18))
    lamp='bank'+str(i+1)
    paint(lamp,.27,.32,emission_color=cold,emission_luminance=6)
    box(lamp,(0,2.75,-d),(.25,.005,1.15),name='Diffuser'+str(i+1),visible_shadow=False,visible_diffuse=False,visible_transmission=False)
    for x in (-.142,.142):box('nickel',(x,2.749,-d),(.015,.015,1.2))
    keys=[]
    for f in range(240):
        if not i:
            v=1 if f<152 or 168<=f<198 else 1.6 if 212<=f<224 else 0
        else:v=1 if f<start else [.2,.85,.1,.55,0,0][min(f-start,5)]
        eps=.05 if 168<=f<198 else .04 if 212<=f<224 else .02
        if v or not keys or keys[-1][1]:keys.append((f,v*(1+U(-eps,eps))))
    nt(name,'energy',[(f,v*2.85) for f,v in keys])
    mt(lamp,'emission_luminance',[(f,v*6.8) for f,v in keys])
M['draught']=dict(program='mist',extinction_majorant=.06)
box('draught',(0,.166,-9.5),(2.395,.37,24.95),name='Floor mist')
box('lino',(0,-.065,-9.5),(2.68,.13,25.28),name='Wet floor')
box('ceiling',(0,2.864,-9.5),(2.65,.128,25.26))
box('paint',(0,1.4,3.065),(2.64,2.9,.13))
for x in (-.9,-.3,.3,.9):box('trim',(x,2.796,-9.5),(.011,.01,25))
for i in range(42):box('trim',(0,2.796,2.8-.6*i),(2.4,.009,.009))
# Wall openings, skirting, bullnose and returned rail ends
for side in (-1,1):
    def segment(lo,hi):
        z=-(lo+hi)/2;l=hi-lo
        for m,x,y,w,h in [('paint',1.26,2.026,.12,1.552),('ceramic',1.258,.625,.12,1.25),('trim',1.193,1.25,.028,.026),('trim',1.188,.055,.03,.11),('rubber',1.172,.017,.018,.034)]:
            box(m,(x*side,y,z),(w,h,l))
        rail=1.102*side
        rod('bronze',(rail,.9,-lo-.082),(rail,.9,-hi+.082),.037)
        for d in np.linspace(lo+.1,hi-.1,ceil(l/1.2)+1):
            rod('steel',(rail,.889,-d),(1.2*side,.805,-d),.011)
            box('steel',(side*1.19,.805,-d),(.025,.088,.05))
        for a in [lo+.085,hi-.085]:
            rod('bronze',(rail,.9,-a),(side*1.2,.9,-a),.033)
            oval('bronze',(rail,.9,-a),(.037,)*3)
    last=-3
    for i,d in enumerate([3.2,8.2,13.2,18.2]):
        segment(last,d-.45);last=d+.45
        ajar=(side<0)==(i%2==0)
        box('paint',(1.26*side,2.45,-d),(.12,.7,.9))
        for s in (-1,1):
            box('trim',(1.226*side,1.071,-d+s*.47),(.166,2.142,.055))
            box('steel',(1.146*side,1.06,-d+s*.455),(.013,2.12,.015))
        box('trim',(1.226*side,2.117,-d),(.166,.06,1.))
        for s in [-1,1]:
            box('void',(side*2.25,1.11,-d+s*.54),(2.05,2.27,.08))
            box('void',(side*2.25,1.08+s*1.12,-d),(2.05,.08,1.15))
        box('void',(3.267*side,1.09,-d),(.084,2.29,1.15))
        leaf=add(('East' if side>0 else 'West')+str(i+1),translation=[1.259*side,0,-d-.45],rotation=dict(euler=[0,side*radians(26 if ajar else 0),0]))
        box('enamel',(0,1.05,.45),(.052,2.10,.9),leaf)
        box('steel',(-.027*side,.16,.45),(.005,.25,.84),leaf)
        box('nickel',(-side*.029,1.,.792),(.009,.241,.054),leaf)
        rod('nickel',(-.034*side,1.04,.79),(-.084*side,1.04,.79),.017,leaf)
        rod('nickel',(-.084*side,1.04,.79),(-.084*side,1.04,.656),.013,leaf)
        box('rubber',(-.028*side,1.58,.46),(.006,.196,.276),leaf)
        box('paper',(-.033*side,1.58,.46),(.006,.151,.241),leaf)
        for j in range(4):box('trim',(-.037*side,1.61-.021*j,.43),(.003,.005,.125+.04*(j%2)),leaf)
        for j in range(2):box('steel',(1.171*side,1.36+j*.088,-d-.666),(.055,.074,.094))
    segment(last,22)
    box('paint',(side*1.117,1.4,-22.065),(.334,2.8,.13))
    box('trim',(side*.941,1.107,-21.99),(.071,2.214,.123))
    x=side*.45
    for s in [-1,1]:
        box('enamel',(x+s*.275,1.1,-22),(.35,2.2,.065))
        box('steel',(x+s*.102,1.57,-21.965),(.018,.68,.027))
    box('enamel',(x,.63,-22),(.2,1.26,.065))
    box('enamel',(x,2.045,-22),(.2,.31,.065))
    box('glass',(x,1.575,-22),(.199,.632,.007))
    for j in range(9):box('steel',(x+.022*(j-4),1.576,-22.005),(.001,.632,.001))
    for j in range(27):box('steel',(x,1.575+.023*(j-13),-22.005),(.2,.001,.001))
    box('steel',(x,.185,-21.962),(.83,.28,.016))
    box('nickel',(x,.965,-21.906),(.78,.052,.06))
    for s in [-1,1]:box('steel',(x+s*.344,.966,-21.935),(.048,.089,.074))
    box('void',(side*1.25,1.39,-23),(.1,2.92,2.28))
    box('void',(0,1.4+1.45*side,-23),(2.5,.1,2.28))
box('paint',(0,2.5,-22.065),(1.91,.6,.13))
box('trim',(0,2.206,-22),(1.94,.065,.126))
box('void',(0,1.4,-24.05),(2.6,2.92,.1))
# IV tree with five spokes and twin hooks, cart on its side
iv=add('Drip',translation=[-.75,.218,-10.4])
rod('nickel',(0,0,.81),(0,-.13,-.955),.013,iv)
rod('steel',(0,0,.81),(0,-.063,-.02),.022,iv)
rod('rubber',(0,-.063,.02),(0,-.068,-.043),.03,iv)
for k in range(5):
    x=.232*sin(k*tau/5);y=.232*cos(k*tau/5)
    rod('steel',(0,0,.8),(x,y,.896),.013,iv)
    oval('rubber',(x,y,.912),(.027,.029,.028),iv)
for s in (-1,1):
    rod('nickel',(0,-.13,-.94),(s*.21,-.18,-.95),.008,iv)
    rod('nickel',(s*.21,-.18,-.95),(s*.21,-.18,-.887),.007,iv)
cart=add('Trolley',translation=[.704,.223,-15.8],rotation=dict(euler=[0,.105,0]))
for x in [-.336,.349]:
    box('steel',(x,0,0),(.022,.436,.674),cart)
    for y in (-.207,.207):box('nickel',(x+.024,y,0),(.054,.016,.684),cart)
for y in (-.201,.201):
    for z in (-.318,.318):
        rod('nickel',(-.4,y,z),(.36,y,z),.015,cart)
        oval('rubber',(-.399,y*.87,z),(.045,.044,.023),cart)
# Scatter uses Vork's seeded candidate positions, with exclusions for large silhouettes.
corners=[[s*x,0,-d] for s in (-1,1) for x,d in [(.56,4.21),(.56,18.78),(.988,4.21),(.988,18.78)]]
request=dict(scene=dict(version=2,nodes=[],geometry=dict(strips=dict(attributes=dict(POSITION=dict(type='vec3',data=corners)),indices=dict(type='u32',data=[0,1,2,1,3,2,4,6,5,5,6,7])),page=dict(std='box',size=[.21,.001,.28]))),name='litter',geometry='strips',instance='page',density=16,distance_min=.298,seed=1974)
scatter=json.loads(subprocess.check_output(['vork','geo','scatter','-'],input=json.dumps(request).encode()))
pts=scatter['buffers']['litter_instances_TRANSLATION']['data']
tiles=[(-.813,-6.6),(.795,-11.84),(-.792,-17.42)]
for x,z in tiles:box('fiber',(x,.011,z),(.551,.022,.581),rot=[0,U(-.24,.24),0])
pages=Surface();count=0
for x,y,z in pts:
    if any(hypot(x-a,z-b)<.61 for a,b in tiles) or x<0 and abs(z+10.4)<1.22 or x>0 and abs(z+15.8)<.61:continue
    a=U(0,tau);k=U(.007,.036);b=U(-1,1)
    def page(u,v):
        l=u-.5;w=v-.5
        return (x+.208*l*cos(a)-.274*w*sin(a),.001+U(0,.004)+k*(l+b*w)**2+.006*abs(sin(6*u+v)),z+.208*l*sin(a)+.274*w*cos(a))
    pages.grid(7,9,page,True);count+=1
    if count==33:break
assert count>=25,count
pages.emit('paper','Files')
print('Pages',count)
ghost=add('Patient',translation=[-.35,0,-21],pass_index=70)
nt('Patient','translation',[(f,[x,0,-d]) for f,x,d in stops])
nt('Patient','visible',[(0,True),(152,False)])
def drift(x,y,z):
    t=max(0,1-y/.95)**1.7
    return (.035*t,0,.011*t*sin(x*31+y))
def profile(surface,rows,steps=76,fold=.0):
    # Lower-to-upper cross sections, forward is positive Z
    def location(u,v):
        t=tau*u; i=min(len(rows)-2,int(v*(len(rows)-1)))
        s=v*(len(rows)-1)-i
        y,x,z,w,b=[a+s*(c-a) for a,c in zip(rows[i],rows[i+1])]
        wrinkle=fold*(sin(t*17+sin(t*5+y*2)*1.36+y*2)+.5*sin(t*29+y*4)+.51*cos(t*7-y*3)+.28*sin(t*48+y*6))
        return x+sin(t)*(w+wrinkle),y+fold*(.7*sin(9*t)+.45*sin(t*4))*max(0,1-y)+(.005*sin(5*t+.3)+.008*cos(2*t))*max(0,1-abs(y-1.1)*10) if fold else y,z+cos(t)*(b+wrinkle)
    surface.grid(steps,3*(len(rows)-1),location)
gown=Surface()
profile(gown,[(h,0,z,w,d) for h,z,w,d in [
    (.083,.015,.19,.16),(.12,.013,.188,.158),(.14,.012,.182,.148),(.36,.014,.164,.134),(.55,.012,.15,.122),(.81,.003,.159,.131),(.919,0,.148,.131),(.962,0,.136,.12),(1.026,0,.13,.11),(1.13,0,.134,.105),(1.212,.01,.146,.119),(1.257,.016,.151,.117),(1.315,.007,.161,.097),(1.36,0,.177,.095),(1.387,0,.149,.087),(1.42,0,.062,.064)]],180,.0077)
for s in (-1,1):
    profile(gown,[(y,s*x,.005,w,z) for y,x,w,z in [(1.096,.196,.058,.067),(1.112,.196,.059,.07),(1.19,.186,.051,.063),(1.312,.166,.057,.086),(1.358,.154,.05,.068),(1.386,.138,.021,.036)]],60,.0037)
    arm=Surface()
    profile(arm,[(y,x*s,z,w,d) for y,x,z,w,d in [(.583,.202,.038,.015,.016),(.624,.204,.038,.028,.033),(.672,.202,.036,.026,.03),(.736,.2,.03,.021,.025),(.82,.201,.021,.027,.033),(.948,.197,.004,.036,.042),(1.004,.195,0,.034,.036),(1.057,.195,0,.038,.042),(1.2,.178,0,.042,.052)]],38)
    arm.emit('skin','Wrist'+str(s),ghost)
    for j in range(5):
        oval('skin',((.185+.009*j)*s,.581+abs(2-j)*.011,.061-.011*j),(.007,.057-.006*abs(j-2),.008),ghost,rotation=dict(euler=[-.11,.1,s*-.075]))
    oval('skin',(.084*s,.137,0),(.039,.135,.047),ghost)
    oval('sole',(.084*s,.034,.039),(.047,.034,.107),ghost)
    for j in range(5):oval('sole',(s*(.051+.016*j),.013,.145-.005*j),(.011,.013,.023),ghost)
gown.emit('linen','Gown',ghost,drift)
oval('skin',(0,1.405,-.001),(.062,.092,.065),ghost)
head=add('Nape',parent=ghost,translation=[0,1.419,.005])
nt('Nape','rotation',[(0,dict(euler=[radians(18),0,0])),(124,dict(euler=[0,0,0]))])
oval('skin',(0,.105,.022),(.081,.109,.089),head)
oval('locks',(0,.115,.014),(.097,.116,.108),head)
# Curtain follows the scalp over the crown, weighted back to vertical when bowed.
curtain=Surface()
for j in range(325):
    a=U(-pi,pi);l=U(.365,.582);phase=U(0,tau);w=U(.00055,.009)
    if j<80:a=tau*j/80;w=.011
    rad=U(.104,.125)
    def lock(u,t):
        f=min(pi/2,t*4.6);drop=max(0,t-pi/9.2)/.65852
        angle=a+.091*sin(phase+4*t)+.045*drop*sin(9*t+phase)+.12*drop
        d=rad*sin(f)+.009*drop+.005*sin(7*t+phase)+w*.25*sin(pi*u)
        x=sin(angle)*d+(u-.5)*w*cos(angle)+.007*sin(t*6+phase)*drop+.015*sin(4*t)*drop
        z=cos(angle)*(d+.018+.016*drop)+.01-(u-.5)*w*sin(angle)
        return (x,.114+.115*cos(f)-l*drop,z)
    curtain.grid(3,26,lock,True)
curtain.emit('locks','Curtain',head,lambda x,y,z:(.029*max(0,-y/.45)**1.8,0,.009*max(0,-y/.45)**2))
# Extra bend in bowed pose compensates for rotating the roots at the nape.
geo['Curtain']['morphs']['gravity']=dict(POSITION=put([[0,.025*min(0,y),-.35*min(0,y)] for x,y,z in curtain.p]))
head['children'][-1]['morph_weights']['gravity']=1
track(['nodes','Curtain','morph_weights','gravity'],[(0,1),(124,0)])
# Centre the anatomical eye on the world optical axis, offset the part to camera right.
close=add('Visitor',translation=[0,1.52,-1.92],visible=False,pass_index=71)
nt('Visitor','visible',[(0,False),(212,True),(224,False)])
nt('Visitor','translation',[(f,[0,1.52,-d]) for f,d in rush])
nt('Visitor','rotation',[(f,dict(euler=[0,0,radians((f-212)*5/11)])) for f,d in rush])
socket=add('Socket',parent=close,translation=[.029,0,0])
def rim(u,top):
    x=.028*(u-.5)
    y=.0014*(u-.5)+sin(pi*u)**.734*((.0086-.0015*u+.00047*sin(6.28*u)) if top else (-.0056-.0014*u))
    return x,y
def bulge(x,y):
    rr=x*x+y*y
    return sqrt(max(.00001,.0168**2-rr))-.0168+.00052*(exp(-rr/.000031)-1)
def globe(u,v):
    x,y=rim(u,False)
    y+=(rim(u,True)[1]-y)*v
    return x,y,bulge(x,y)
eye=Surface();eye.grid(120,64,globe);eye.emit('cornea','Eye',socket,pass_index=72)
skin=Surface();water=Surface();lashes=Surface()
for top in [False,True]:
    sign=1 if top else -1
    def face(u,v):
        x,y=rim(u,top);z=bulge(x,y)
        k=v**1.55;h=.139*k
        lift=.00195*(1-exp(-h/.001))+.0026*(1-exp(-h/.011))
        fold=-.00135*exp(-((h-.0044-.001*sin(5*u))/.0012)**2)
        ridge=.000095*sin(1780*h+3*sin(4*u+h*237)+.8*sin(16*u))*exp(-h*75)
        return x*(1+k*4.6), y+sign*h,z+.00012+lift+fold+ridge-.005*k
    skin.grid(125,100,face,not top)
    def lining(u,v):
        x,y=rim(u,top)
        return x,y+sign*(v-.32)*.00098,bulge(x,y)+.00016+.00065*v+.00031*sin(pi*v)
    water.grid(100,7,lining,not top)
    for j in range(74 if top else 41):
        q=U(.092,.972);a,b=rim(q,top);c=bulge(a,b)+.00065
        length=U(.002,.0062)*(1 if top else .62);lean=U(-.5,.46)+.76*(q-.5)
        def lash(u,t):
            return a+length*lean*t+.000202*(u-.5)*(1-.97*t),b+sign*(.00039+length*t*t*.78),c+length*(t-.36*t*t)
        lashes.grid(1,6,lash,not top)
for s in [-1,1]:
    def corner(u,v):
        k=abs(2*v-1)
        x=s*(.014+.0644*k**1.55+.052*u)
        return x,.0007*s+copysign(.139*k**1.55,v-.5),-.008+.006*(1-exp(-80*u))+.002*k
    skin.grid(40,90,corner,s<0)
skin.emit('orbit','Lids',socket)
water.emit('lid','Meniscus',socket)
lashes.emit('lash','Lashes',socket)
oval('lid',(-.01285,-.00052,-.00646),(.0014,.00061,.00089),socket)
# Three layers of sculpted tapered locks plus individual flyaway strands.
mane=Surface()
for s in [-1,1]:
    for j in range(565):
        base=j<72
        dist=j*.00334 if base else .24*R.random()**1.61
        width=.0069 if base else (U(.001,.0059) if j<205 else U(.00007,.00064))
        depth=U(.003,.008) if base else U(.009,.024)
        phi=U(0,tau);twist=U(-.63,.63);wave=U(.0009,.006)
        def strand(u,v):
            y=.155-.31*v
            edge=-.004+.025*exp(-((y-.001)/((.059 if y>0 else .04)+s*.007))**2)+.00165*sin(y*54+1.2*s)
            edge+=.00094*sin(y*101+phi)+.0014*sin(36*y+phi)
            x=.029+s*(edge*exp(-dist*22)+dist+wave*sin(45*y+phi)*min(1.,dist*50)+width*(u-.47))+.086*y+.0023*sin(47*y+.55+dist*96)+.004*sin(61*y+phi)*min(1,dist*80)+.00054*sin(177*y+phi)+.0016*sin(66*y+dist*187)
            z=depth*(1-.66*exp(-dist*85)*min(1,max(0,y)*38))-.024*abs(y)+.0035*sin(y*38+phi)+width*(.24*sin(pi*u)+twist*u)+.001*cos(91*y+phi)
            return x,y,z
        mane.grid(5 if j<205 else 1,48,strand,s>0)
# Fine strands slipping across forehead and lower cheek, clear of centre.
for j in range(107):
    sign=R.choice((-1,1));a=U(-.012,.013);w=U(.000055,.00028)
    k=U(.042,.36)*sign;phi=U(0,6.28);dz=U(.006,.013)
    def loose(u,v):
        y=.137-.274*v
        x=.029+sign*(.017+abs(a))+(u-.5)*w+k*y+.0028*sin(94*y+phi)+.0024*sin(45*y+phi)
        return x,y,dz+sin(y*65+phi)*.003
    mane.grid(1,54,loose,True)
# Strays curling in under the lower lid. Keep the upper incident rays clear.
for j in range(71):
    a=U(.012,.025);phi=U(0,tau);w=U(.00005,.00038)
    s=R.choice([-1,1]);slope=U(.26,.72);z=U(.004,.013)
    def curl(u,v):
        y=.13-.26*v
        return .029+s*(a+slope*y+.0018*sin(y*87+phi))+(u-.5)*w,y,z+.002*sin(64*y+phi)
    mane.grid(1,48,curl,s>0)
mane.emit('locks','Wet hair',close)
dump()
