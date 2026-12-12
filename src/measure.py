"""Quantify study images and verify the decoded proxy against Vork's exposure data."""
from pathlib import Path
import json,subprocess,sys
from PIL import Image,ImageDraw
import numpy as np
def y(a):return a@np.array([.2126,.7152,.0722])
js=lambda file:json.loads(Path(file).read_text())
boxes=js('notes/projections.json')
a=js('scene/study.json');b=js('scene/corridor.json')
a['render']['resolution']=b['render']['resolution']
assert a==b
print('| Frame | P01 | P05 | P25 | P50 | P75 | P95 | P99 | Black % | Clipped % | Projected box in pixels |')
print('|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|')
readings=[]
for j,f in enumerate([12,100,136,180,214]):
    im=np.array(Image.open(f'keyframes/{f:03d}.png').convert('RGB'))
    assert im.shape==(540,960,3)
    l=y(im)
    bounds=['Patient '+str(boxes[0][j]['box']) if f<152 else 'Empty' if f==180 else 'Eye '+str(boxes[2][5]['box'])]
    print('|',f,'|',' | '.join('%.1f'%q for q in np.percentile(l,[1,5,25,50,75,95,99])),'| %.3f | %.3f |'%(100*np.mean(l<=2),100*np.mean(im.max(axis=2)>=254)),*bounds,'|')
    if f!=214:
        wall=l[76:183,215:283];readings.append('Frame %d wall P50 %.1f'%(f,np.median(wall)))
    if f==12:
        pool=l[468:540,445:516];readings.append('Wet floor P95 / P99 / peak %.1f / %.1f / %.1f'%(*np.percentile(pool,[95,99]),pool.max()))
    if f==214:
        eye=l[260:293,533:600];readings.append('Eye P05 / P95 / peak %.1f / %.1f / %.1f'%(*np.percentile(eye,[5,95]),eye.max()))
print('\n'+' · '.join(readings)+'.')
s=js('notes/state.json')
def read(v):return np.fromfile('scene/'+v['file'],dtype='<f4',count=v['count']*3,offset=v['offset']).reshape(-1,3)
for name in ('Gown','Curtain'):
    g=b['geometry'][name];p=read(g['attributes']['POSITION']);v=read(g['morphs']['drift']['POSITION'])
    hem=p[:,1]<p[:,1].min()+.025
    vals=np.array(s['nodes.'+name+'.morph_weights.drift'])[95:98,0]
    delta=(v[hem,None,:]*vals[None,:,None])*1000
    dx=delta[:,:,0].mean(axis=0)
    dist=np.linalg.norm(np.diff(delta,axis=1),axis=2)
    print('\n%s mean lower-edge X displacement in mm, 95 → 96 → 97, %.3f → %.3f → %.3f. Maximum local step %.3f / %.3f mm.'%(name,*dx,*dist.max(axis=0)))
print('\nVork close-up projected boxes at frames 212 / 214 / 223, before clipping')
for i in range(4,7):print('-',boxes[1][i]['box'],'with eye',boxes[2][i]['box'])
if 'proxy' not in sys.argv:sys.exit()
vid='notes/proxy.mp4'
stats=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',vid]))['streams']
assert len(stats)==1 and stats[0]['r_frame_rate']=='24/1' and float(stats[0]['duration'])==10
assert [stats[0][k] for k in ('width','height')]==[320,180]
seq=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',vid,'-f','rawvideo','-pix_fmt','rgb24','-']),dtype='u1').reshape(-1,180,320,3)
assert len(seq)==240
l=y(seq);blank=np.array([152<=i<168 or 198<=i<212 or i>=224 for i in range(240)])
assert l[blank].max()<=2 and l[~blank].mean((1,2)).min()>5
print('\nDecoded one silent 320 × 180 video stream, 240 frames, 24 fps, 10.000 s. Black frames 152–167, 198–211 and 224–239. Peak black Y′ %.2f. Minimum lit frame mean Y′ %.2f.'%(l[blank].max(),l[~blank].mean((1,2)).min()))
print('\nMean Y′ inside the central strip (x 140–179, y 96–159) during the hold %.2f and empty return %.2f. Minimum peak Y′ in the scare eye region %.2f.'%(l[126:152,96:160,140:180].mean(),l[168:198,96:160,140:180].mean(),l[212:224,74:104,175:211].max((1,2)).min()))
frames=[12,39,40,61,62,80,81,95,96,109,110,123,124,151,152,167,168,197,198,211,212,214,223,224,239]
sheet=Image.new('RGB',(1600,1000),(24,26,26));draw=ImageDraw.Draw(sheet)
for i,f in enumerate(frames):
    x=i%5*320;yy=i//5*200;sheet.paste(Image.fromarray(seq[f]),(x,yy));draw.text((x+8,yy+182),str(f),fill=(210,220,222))
sheet.save('notes/beats.png')
