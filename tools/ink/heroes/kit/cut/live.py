"""Cuts parts out of Kit's paintings. An outline is a few points; between them the cut follows the drawn ink line."""
import pathlib
import numpy as np, cv2
from PIL import Image
from skimage.graph import route_through_array
S=str(pathlib.Path(__file__).resolve().parents[5]/'resources/sprites/src/kit')+'/'
_c={}
def load(name):
    if name not in _c: _c[name]=np.asarray(Image.open(S+name+'.png').convert('RGBA')).astype(np.float32)/255
    return _c[name]
def cost(name):
    k=name+'#c'
    if k not in _c:
        a=load(name); l=a[...,:3].max(-1)*a[...,3]+(1-a[...,3])*.55
        l=cv2.GaussianBlur(l,(0,0),.7); _c[k]=.02+l**1.6
    return _c[k]
def path(name,pts,closed=True):
    """pts: (x,y) follows the ink from the point before; (x,y,0) goes straight."""
    c=cost(name);h,w=c.shape;out=[];n=len(pts)
    for i in range(n if closed else n-1):
        p=pts[i];q=pts[(i+1)%n];x0,y0=p[0],p[1];x1,y1=q[0],q[1]
        if len(q)>2: 
            m=max(abs(x1-x0),abs(y1-y0),1);out+=[(x0+(x1-x0)*t/m,y0+(y1-y0)*t/m) for t in range(m)];continue
        r=14;ax,bx=max(0,min(x0,x1)-r),min(w,max(x0,x1)+r);ay,by=max(0,min(y0,y1)-r),min(h,max(y0,y1)+r)
        # stay near the straight line, so that the cut does not run off along another line
        yy,xx=np.mgrid[ay:by,ax:bx];dx,dy=x1-x0,y1-y0;L=max(1e-6,(dx*dx+dy*dy)**.5)
        d=np.abs((xx-x0)*dy-(yy-y0)*dx)/L
        cc=c[ay:by,ax:bx]*(1+(d/9)**2)
        idx,_=route_through_array(cc,(y0-ay,x0-ax),(y1-ay,x1-ax),fully_connected=True,geometric=True)
        out+=[(x+ax,y+ay) for y,x in idx[:-1]]
    return np.array(out,np.float32)
def snap(name,p,r=3):
    x,y=p[0],p[1];c=cost(name);b=min(((c[yy,xx]+.004*((xx-x)**2+(yy-y)**2)**.5,xx,yy) for yy in range(max(0,y-r),min(c.shape[0],y+r+1)) for xx in range(max(0,x-r),min(c.shape[1],x+r+1))))
    return (b[1],b[2])
def mask(name,pts,grow=1.5,closed=True):
    q=[p if len(p)>2 else snap(name,p) for p in pts]
    P=path(name,q);h,w=cost(name).shape
    m=np.zeros((h*4,w*4),np.uint8);cv2.fillPoly(m,[np.round(P*4+1.5).astype(np.int32)],255)
    if grow: m=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(grow*8)|1,)*2))
    m=cv2.GaussianBlur(m,(0,0),2)
    return cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255,P
