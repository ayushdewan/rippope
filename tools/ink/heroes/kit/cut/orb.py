"""The orb without the two bands that turn: they are drawn anew in every frame."""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from parts import *
def line(pts,w):
    m=np.zeros((4096,2752),np.uint8);cv2.polylines(m,[np.round(np.float32(pts)*4+2).astype(np.int32)],False,255,int(w*4),cv2.LINE_AA);return cv2.resize(m,(688,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
def disc(cx,cy,rx,ry):
    m=np.zeros((4096,2752),np.uint8);cv2.ellipse(m,(int(cx*4+2),int(cy*4+2)),(int(rx*4),int(ry*4)),0,0,360,255,-1,cv2.LINE_AA);return cv2.resize(m,(688,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
a=load('tier1_idle');solid=np.clip((a[...,3]-.8)/.18,0,1)
band=np.maximum(line([(384,194),(405,192),(425,190),(448,190),(470,194),(486,201),(500,212)],17),line([(470,146),(464,160),(455,186),(446,210),(437,232),(434,248)],18))
glass=disc(444.5,196,43,42)
known=(glass>.98)&(band<.02);hole=(glass>.02)&~known
rgb=fill(a[...,:3].copy(),known,hole,r=5,levels=3)
# clean glass inside the copper rim: dark at the edge, lit from the upper left, smoke turning in it
yy,xx=np.mgrid[0:1024,0:688].astype(np.float32);nx,ny=(xx-444.5)/35,(yy-196)/34.5;rr=np.hypot(nx,ny)
smoke=cv2.GaussianBlur(rgb,(0,0),2.2);lum=smoke.mean(-1);lum=(lum-lum[rr<.95].mean())
base=np.array([.86,.10,.13])*(1-np.clip(rr,0,1)[...,None]**2.2)+np.array([.36,.02,.05])*np.clip(rr,0,1)[...,None]**2.2
base=base+lum[...,None]*np.array([.9,.5,.5])
lit=np.exp(-(((nx+.34)/.30)**2+((ny+.42)/.20)**2));base=base*(1-lit[...,None]*.85)+np.array([1.,.86,.82])*lit[...,None]*.85
low=np.clip(1-np.abs(rr-.80)/.09,0,1)*np.clip((nx+ny)/1.2-.35,0,1);base=base+low[...,None]*np.array([.9,.45,.35])
t=np.clip((1.02-rr)/.05,0,1)[...,None];rim=np.clip(1-np.abs(rr-1.02)/.045,0,1)[...,None]
rgb=rgb*(1-t)+base*t;rgb=rgb*(1-rim)+np.array([.13,.03,.04])*rim
d=cv2.distanceTransform((glass>.5).astype(np.uint8),cv2.DIST_L2,5);ink=np.clip((3.2-d)/1.4,0,1)[...,None];g=rgb*(1-ink)+np.array([.10,.04,.04])*ink
o=(np.dstack([g,glass]).clip(0,1)*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/orb_glass.png')
# the great ring with its spike and four stones
big=disc(438.5,193,66,64);hole=disc(439,193,49,48)
boss=np.maximum.reduce([disc(437,136,13,14),disc(381,196,13,13),disc(497,211,13,13),disc(436,247,13,13)]);spike=np.maximum(poly([(434,86),(450,114),(446,126),(426,126),(422,114)]).astype(np.float32),np.maximum(poly([(426,254),(450,250),(438,276),(430,276)]).astype(np.float32),poly([(372,186),(372,206),(358,196)]).astype(np.float32)))
spike=np.maximum(spike,poly([(505,200),(516,212),(506,222)]).astype(np.float32))
arc=big*(1-hole);yy,xx=np.mgrid[0:1024,0:688].astype(np.float32);cx,cy=439,193
sx=np.where(xx>cx,2*cx-xx,xx);sy=np.where((xx>cx)&(yy>cy),2*cy-yy,yy)          # the painted left side also makes the right one
ring=cv2.remap(np.dstack([a[...,:3],solid]),sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_LINEAR)
top=np.maximum(boss,spike);top*=solid;ar=arc*np.maximum(ring[...,3],arc>.9)
rgb=ring[...,:3]*(1-top[...,None])+a[...,:3]*top[...,None];al=np.maximum(ar,top)
dd=cv2.distanceTransform((al>.5).astype(np.uint8),cv2.DIST_L2,5);ink=(np.clip((2.4-dd)/1.4,0,1)*.9)[...,None];rgb=rgb*(1-ink)+np.array([.12,.06,.04])*ink
o=(np.dstack([rgb,al]).clip(0,1)*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/orb_ring.png')
# its light
yy,xx=np.mgrid[0:1024,0:688];r=np.hypot(xx-440,yy-194)/112;v=np.clip(1-r,0,1)**1.6*.62
o=(np.dstack([np.full_like(v,1.0),np.full_like(v,.25),np.full_like(v,.30),v])*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/orb_glow.png')
