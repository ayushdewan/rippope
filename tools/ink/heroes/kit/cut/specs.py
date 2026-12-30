"""Takes the spectacles off the hurt head, so that they can be knocked askew. What is under them is only skin and shadow: they never leave his nose."""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from orb import *
h=np.asarray(Image.open(f'{OUT}/hurt_head.png')).astype(np.float32)/255
m=np.maximum.reduce([disc(219.3,182.3,12.6,12.8),disc(249.3,168.8,12.2,12.4),line([(231,176),(239,172)],6),line([(186,186),(206,185)],5.5)])
o=(np.dstack([h[...,:3],h[...,3]*m])*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/hurt_specs.png')
hole=cv2.dilate(m,np.ones((3,3)))>.02;yy,xx=np.mgrid[0:1024,0:688]
skin=(h[...,0]>.62)&(h[...,1]>.36)&(h[...,2]>.22)&(xx>192)&(xx<262)&(yy>150)&(yy<205)&~hole&(h[...,3]>.98)
rgb=fill(h[...,:3].copy(),skin,hole,r=3,levels=3);d=cv2.distanceTransform(hole.astype(np.uint8),cv2.DIST_L2,5)
rgb[hole]=(rgb*np.array([.80,.68,.62]))[hole]
o=(np.dstack([rgb,h[...,3]]).clip(0,1)*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/hurt_bare.png')
