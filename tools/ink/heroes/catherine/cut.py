#!/usr/bin/env python3
"""Cuts Catherine's paintings into the parts of her puppet, and paints what each part hides. Writes parts/*.png, for hero.py.

    uv run --with numpy --with pillow --with opencv-python-headless --with scikit-image tools/ink/heroes/catherine/cut.py [part ...]

_l and _r are the left and right of the picture: arm l throws, hand r holds the book. All parts lie where they are in tier1_idle.png.
A path is a list of places: (x, y) runs along the darkest way from the place before it, which is the ink line of the painting; (x, y, 0) goes
straight there.
"""
import pathlib, sys
import numpy as np, cv2
from PIL import Image
from skimage.graph import route_through_array
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import props
SRC=str(HERE.parents[3]/'resources/sprites/src')+'/'
OUT=HERE/'parts'
class Pic:
    def __init__(s,name):
        s.name=name; s.px=np.asarray(Image.open(SRC+name+'.png').convert('RGBA')).astype(np.float32)
        a=s.px[...,3:]/255; rgb=s.px[...,:3]*a+255*(1-a)
        lum=rgb@np.array([.3,.59,.11],np.float32); lum=cv2.GaussianBlur(lum,(0,0),.8)
        s.cost=(lum/255)**1.3+.03
        s.h,s.w=lum.shape
    def path(s,pts):
        out=[]; n=len(pts)
        for i in range(n):
            p=pts[i-1]; q=pts[i]
            if len(q)>2: out.append((q[0],q[1])); continue
            x0=max(0,min(p[0],q[0])-14); x1=min(s.w,max(p[0],q[0])+15); y0=max(0,min(p[1],q[1])-14); y1=min(s.h,max(p[1],q[1])+15)
            c=s.cost[y0:y1,x0:x1]
            cl=lambda v,lo,hi:min(max(v,lo),hi-1)
            r,_=route_through_array(c,(cl(p[1],y0,y1)-y0,cl(p[0],x0,x1)-x0),(cl(q[1],y0,y1)-y0,cl(q[0],x0,x1)-x0),fully_connected=True,geometric=True)
            out+=[(b+x0,a+y0) for a,b in r]
        return np.array(out,np.float32)
    def snap(s,pts,r=5):
        """Moves each running point onto the darkest pixel near it."""
        o=[]
        for p in pts:
            if len(p)>2: o.append(p); continue
            x,y=p; x0=max(0,x-r);y0=max(0,y-r); c=s.cost[y0:y+r+1,x0:x+r+1]
            yy,xx=np.mgrid[y0:y0+c.shape[0],x0:x0+c.shape[1]]; k=c+.012*np.hypot(xx-x,yy-y)
            j=np.unravel_index(k.argmin(),k.shape); o.append((int(xx[j]),int(yy[j])))
        return o
    def mask(s,pts,grow=2.0,holes=()):
        p=s.path(s.snap(pts)); m=np.zeros((s.h,s.w),np.uint8)
        cv2.fillPoly(m,[np.round(p*16).astype(np.int32)],255,cv2.LINE_AA,4)
        for h in holes: cv2.fillPoly(m,[np.round(s.path(s.snap(h))*16).astype(np.int32)],0,cv2.LINE_AA,4)
        m=m.astype(np.float32)/255
        if grow:
            r=int(np.ceil(grow)); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); m=cv2.dilate(m,k)
        return cv2.GaussianBlur(m,(0,0),.6),p
    def part(s,pts,grow=2.0,holes=()):
        m,p=s.mask(pts,grow,holes); o=s.px.copy(); o[...,3]*=m; return o,p
def over(b,t):
    ta=t[...,3:]/255; ba=b[...,3:]/255; a=ta+ba*(1-ta)
    return np.concatenate([np.where(a>0,(t[...,:3]*ta+b[...,:3]*ba*(1-ta))/np.maximum(a,1e-4),0),a*255],-1)
def save(o,f): Image.fromarray(o.clip(0,255).round().astype(np.uint8),'RGBA').save(f)

P=Pic('tier1_idle'); H,W=P.h,P.w; INK=np.array([22,12,9],np.float32); rng=np.random.default_rng(3)
paths=dict(
 armR=[(274,250),(290,252),(299,268),(303,285),(300,305),(297,318),(293,330),(300,352,0),(290,440,0),(60,450,0),(60,350,0),(95,350,0),(105,335,0),(119,337,0),(127,357,0),(134,375,0),(141,380,0),(150,378,0),(160,382,0),(172,389,0),(196,378,0),(200,350,0),(223,345),(226,333),(238,318),(240,302),(250,280),(256,262)],
 tail1=[(284,232),(262,232,0),(240,236,0),(222,224,0),(205,222,0),(186,227,0),(172,238,0),(156,256,0),(149,275,0),(148,298,0),(178,284),(190,283),(212,288),(230,280),(246,262),(262,250)],
 tail2=[(262,250),(246,262),(230,280),(212,288),(190,284,0),(150,318,0),(136,345,0),(128,374,0),(134,377,0),(150,376,0),(165,380,0),(226,340,0),(238,318),(240,302),(250,280),(256,262),(274,250)],
 collar=[(284,232),(296,220),(310,220),(335,228),(352,238),(357,221),(366,218),(378,224,0),(396,231,0),(402,242,0),(400,254),(399,262),(390,270),(376,266),(340,250),(310,246),(296,242),(280,243)],
 head=[(284,232),(268,236,0),(225,220,0),(225,150,0),(240,60,0),(340,40,0),(440,70,0),(450,140,0),(440,200,0),(408,232,0),(390,228,0),(381,223,0),(369,219),(357,221),(352,238),(335,228),(310,220),(296,220)],
 torso=[(284,246),(296,242),(310,246),(340,250),(376,266),(390,270),(398,266),(403,280),(414,292),(418,305),(414,325),(407,332),(405,360),(402,385),(409,405),(394,420),(384,412),(372,402),(352,404),(350,416),(338,413),(336,405),(305,405,0),(290,395,0),(300,370,0),(293,330,0),(297,318),(300,305),(303,285),(299,268),(290,252)],
 handL=[(430,410),(445,409),(460,413),(472,419),(479,421),(488,419),(495,417),(498,410),(495,401),(489,393),(488,387),(493,388),(502,401),(505,411),(507,413),(508,403),(505,393),(499,382),(499,376),(503,378),(511,389),(515,400),(515,411),(517,413),(519,404),(518,397),(515,386),(512,376),(515,372),(520,378),(525,388),(527,397),(525,406),(528,407),(535,398),(536,386),(537,377),(540,374),(544,382,0),(544,400,0),(528,424,0),(505,436,0),(484,447,0),(460,443,0),(434,438),(428,428),(426,418)],
 book=[(424,410),(409,402),(408,399),(412,379),(418,374),(424,331),(428,303),(437,301),(436,296),(440,290),(443,284),(449,275),(483,293),(509,308),(522,324),(527,321),(536,299),(550,285),(586,280),(597,281),(603,288),(613,287,0),(622,290,0),(590,400,0),(544,406,0),(500,412,0),(480,421),(472,419),(460,413),(445,409)],
 skirt=[(305,405),(336,405),(338,413),(350,416),(352,404),(372,402),(384,412),(394,420),(409,405),(416,425,0),(428,440,0),(444,474,0),(450,494,0),(443,501),(430,507),(437,560),(445,610),(452,652),(403,669),(337,679,0),(280,671),(247,658),(262,585,0),(267,567,0),(280,520,0),(250,500,0),(240,488,0),(255,464,0),(275,447,0),(268,437,0),(290,406,0)],
 holster=[(257,467),(243,487),(247,498),(262,495),(270,497),(262,510),(247,556),(266,562),(280,567),(286,560),(303,502),(312,503),(311,516),(326,521),(332,508),(347,447),(332,446),(330,444),(327,428),(322,424),(318,436),(310,441),(306,434),(309,422),(300,428),(298,440),(301,450),(292,476),(275,472)],
 flapR=[(270,497),(240,508,0),(214,526,0),(207,548,0),(210,570,0),(218,577,0),(196,600,0),(180,625,0),(180,642,0),(190,658,0),(207,668,0),(204,645),(207,622),(230,592),(256,562),(247,556),(262,510)],
 flapL=[(430,507),(443,501),(451,500,0),(468,550,0),(468,565,0),(455,582,0),(462,620,0),(470,650,0),(466,664,0),(446,675,0),(444,660),(452,651),(445,610),(437,560)],
 legR=[(256,562),(230,592),(207,622),(204,645),(207,664),(190,680,0),(180,700,0),(140,760,0),(140,836,0),(156,838),(178,844),(204,842),(230,825,0),(250,760,0),(290,700,0),(302,674,0),(280,670),(248,657)],
 legL=[(352,674,0),(345,690,0),(340,790,0),(361,820,0),(370,818),(404,816),(430,810,0),(440,790,0),(450,740,0),(440,700,0),(450,672,0),(443,662),(403,668)],
 bootR=[(156,838),(178,844),(204,842),(212,842,0),(212,880,0),(250,960,0),(245,1012,0),(120,1000,0),(120,950,0),(140,890,0),(140,834,0)],
 bootL=[(370,818),(404,816),(424,811),(434,818,0),(434,850,0),(494,900,0),(494,960,0),(350,950,0),(350,890,0),(355,812,0)],
)

class Painted(np.ndarray): pass
def smooth(pts,closed=True):
    """Catmull-Rom through the points; a point with a third value is a corner."""
    p=[np.array(q[:2],np.float32) for q in pts]; c=[len(q)>2 for q in pts]; n=len(p); o=[]
    for i in range(n if closed else n-1):
        a,b=p[i],p[(i+1)%n]; z=p[i-1] if (closed or i>0) else a; e=p[(i+2)%n] if (closed or i+2<n) else b
        ta=(b-a)*.5 if c[i] else (b-z)/2; tb=(b-a)*.5 if c[(i+1)%n] else (e-a)/2
        for t in np.linspace(0,1,12,endpoint=False):
            o.append((2*t**3-3*t*t+1)*a+(t**3-2*t*t+t)*ta+(-2*t**3+3*t*t)*b+(t**3-t*t)*tb)
    if not closed: o.append(p[-1])
    return np.array(o,np.float32)
def poly(pts):
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.round(smooth(pts)*16).astype(np.int32)],255,cv2.LINE_AA,4); return m.astype(np.float32)/255
def diffuse(px,known):
    """Carries the known colours into the unknown, near ones first."""
    k=known.astype(np.float32); out=np.zeros_like(px[...,:3]); done=np.zeros((H,W,1),np.float32)
    for s in (2,4,8,16,32,64):
        w=cv2.GaussianBlur(k,(0,0),s)[...,None]; c=cv2.GaussianBlur(px[...,:3]*k[...,None],(0,0),s)/np.maximum(w,1e-5)
        take=np.clip(w/.12,0,1)*(1-done); out+=c*take; done+=take
    return out/np.maximum(done,1e-4)
def grain(k):
    n=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),2.2); n/=n.std(); return 1+k*n[...,None]
def folds(o,dark,lit):
    """Soft shadows and warm rims on cloth that was painted in, where the painting itself has nothing."""
    free=1-PAINTED_NOW[-1] if PAINTED_NOW else 1
    for area,color,much in [(a,(26,19,20),.62) for a in dark]+[(a,(150,92,44),.45) for a in lit]:
        m=cv2.GaussianBlur(poly(area),(0,0),1.6)*much*(o[...,3]/255)*free; o[...,:3]=np.asarray(o)[...,:3]*(1-m[...,None])+np.array(color,np.float32)*m[...,None]
    return o
PAINTED_NOW=[]
def behind(o,shape,lines=(),mott=.07,dark=60,width=4,shade=1.0,tint=None):
    """Adds `shape` under what is there, in the part's own colours, with pen lines (open lists of points)."""
    lum=o[...,:3]@np.array([.3,.59,.11],np.float32); k3=np.ones((3,3),np.uint8)
    known=(cv2.erode((o[...,3]>250).astype(np.uint8),k3)>0)&(cv2.erode((lum>dark).astype(np.uint8),k3)>0)
    c=diffuse(o,known) if tint is None else np.ones((H,W,3),np.float32)*np.array(tint,np.float32)
    c=c*grain(mott)*shade; m=poly(shape); L=np.zeros((H,W),np.uint8)
    for l in lines: cv2.polylines(L,[np.round(smooth(l,False)*16).astype(np.int32)],False,255,int(width),cv2.LINE_AA,4)
    L=L.astype(np.float32)[...,None]/255; c=c*(1-L)+INK*L
    r=over(np.concatenate([c,(np.maximum(m,L[...,0])*255)[...,None]],-1),o); r=r.view(Painted); r.seen=getattr(o,'seen',o[...,3]/255); return r
def alone(o):
    """Keeps the largest piece, without the scraps of neighbours."""
    n,l,st,_=cv2.connectedComponentsWithStats((o[...,3]>90).astype(np.uint8),connectivity=8); k=1+st[1:,4].argmax()
    o=o.copy(); o[...,3]*=cv2.GaussianBlur(cv2.dilate((l==k).astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),.8); return o
def shave(o,r=3):
    """Takes off thorns: scraps of a neighbour's outline that stick out."""
    a=(o[...,3]>100).astype(np.uint8); k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); m=cv2.dilate(cv2.morphologyEx(a,cv2.MORPH_OPEN,k),np.ones((3,3),np.uint8))
    o=o.copy(); o[...,3]*=cv2.GaussianBlur(m.astype(np.float32),(0,0),.7); return alone(o)
def tuck(parts):
    """Hides at rest what was painted in: nothing may show that the painting does not have."""
    front=np.zeros((H,W),np.float32); own=P.px[...,3]/255
    known=np.max([PAINTED.get(n,parts[n][...,3]/255) for n in ORDER],0); hole=cv2.dilate(own*(1-known),np.ones((5,5)))
    for n in reversed(ORDER):
        o=parts[n]; a=o[...,3]/255
        if n in PAINTED:
            keep=np.maximum(np.maximum(PAINTED[n],front),hole if n[:3]=='leg' else 0); keep=np.where(own>.5,keep,np.minimum(keep,np.maximum(own,PAINTED[n])))
            o[...,3]*=np.clip(keep*1.05,0,1)
        front=front+a*(1-front) if n!='sleeve_r' else front
PAINTED={}
FRONT=dict(legR='flapR skirt bootR',legL='flapL skirt bootL',flapR='skirt holster',flapL='skirt',skirt='torso',tail1='collar armR',tail2='collar armR tail1',head='collar')
def build():
    parts={}
    def cut(n):
        o=alone(P.part(paths[n])[0])
        for f in FRONT.get(n,'').split(): o[...,3]*=1-P.mask(paths[f],1.0 if n in('head','skirt') else 7 if n in('legR','legL') and 'boot' not in f else 2.5)[0]
        return alone(o)

    # legs, up to the hips and down into the boots
    T=dict(tint=(66,57,56),mott=.12)
    c=cut('legR'); PAINTED_NOW.append(np.clip(cv2.erode(c[...,3]/255,np.ones((9,9)))*1.2,0,1))
    p=behind(c,[(195,692),(203,660),(212,620),(228,575),(250,530),(275,495),(330,495),(345,540),(336,600),(318,640),(300,676),(280,694),(230,700)],
        [[(195,692),(203,660),(212,620),(228,575),(250,530),(275,495)],[(298,680),(318,640),(336,600),(345,540)],[(246,560),(268,590),(290,606),(312,612)],[(222,628),(250,650),(282,656)]],**T)
    p=folds(p,[[(246,562),(268,592),(300,610),(330,606),(300,632),(262,616)],[(222,630),(250,652),(290,656),(262,680),(232,664)],[(318,540),(343,545),(334,600),(316,640),(306,620)]],
        [[(206,655),(214,620),(230,578),(238,584),(224,622),(214,660)]])
    parts['leg_l']=behind(p,[(152,828),(210,828),(202,866),(158,866)],[[(153,828),(158,866)],[(209,828),(202,866)]],tint=(50,42,41))
    c=cut('legL'); PAINTED_NOW.append(np.clip(cv2.erode(c[...,3]/255,np.ones((9,9)))*1.2,0,1))
    p=behind(c,[(354,694),(345,640),(338,590),(335,540),(345,495),(425,495),(440,540),(448,600),(447,650),(442,694)],
        [[(356,694),(347,640),(338,590),(335,540),(345,495)],[(441,694),(447,650),(448,600),(440,540),(425,495)],[(446,566),(424,596),(396,612)],[(352,640),(376,662),(404,668)]],**T)
    p=folds(p,[[(446,570),(424,600),(392,616),(420,628),(445,612)],[(350,642),(376,666),(408,670),(384,690),(358,676)],[(426,500),(438,540),(447,600),(436,600),(424,545)]],
        [[(341,560),(349,560),(356,640),(364,690),(356,690),(346,640)]])
    parts['leg_r']=behind(p,[(364,806),(424,806),(418,838),(370,838)],[[(364,806),(370,838)],[(424,806),(418,838)]],tint=(50,42,41))
    parts['boot_l']=cut('bootR'); parts['boot_r']=cut('bootL')
    parts['flap_l']=behind(shave(cut('flapR'),4),[(268,485),(310,470),(318,540),(290,575),(272,556)],[],shade=.6)
    parts['flap_r']=behind(cut('flapL'),[(440,470),(400,480),(405,600),(430,655),(450,655),(446,560)],[],shade=.6)
    s=behind(cut('skirt'),[(312,380),(410,380),(412,425),(320,425)],[]); m=P.mask(paths['holster'],1.0)[0]; s[...,3]*=1-m
    parts['skirt']=behind(s,[(262,462),(290,440),(300,415),(340,440),(352,455),(340,520),(300,560),(283,575),(266,570),(268,540),(262,500),(248,492)],
        [[(258,466),(247,490),(262,503)],[(266,572),(283,515),(302,455)],[(330,447),(300,447,0),(268,452)],[(338,466),(318,468),(292,466)]],mott=.09,shade=.8)
    parts['holster']=cut('holster')
    p=behind(cut('torso'),[(290,246),(280,258),(279,285),(284,315),(293,334),(312,330),(316,262)],[[(284,247),(279,262),(279,285),(284,315),(294,334)]],tint=(196,164,128),mott=.05)
    parts['torso']=behind(p,[(296,250),(300,225),(395,240),(398,268),(376,280)],[],tint=(70,40,30))
    parts['collar']=cut('collar')
    parts['head']=behind(cut('head'),[(300,215),(358,215),(364,258),(296,252)],[[(300,220),(298,252)],[(357,216),(364,258)]],tint=(196,122,84),mott=.02)
    # Reaches up under the jaw, because the wincing head has no neck of its own. The shadow of the jaw lies on it.
    nk=behind(np.zeros_like(P.px),[(308,188),(351,196),(355,224),(334,229),(308,216)],[],tint=(150,84,62),mott=.02)
    nk=behind(nk,[(308,188),(351,196),(355,224),(358,258),(304,254)],[[(308,188),(307,216),(304,254)],[(351,196),(354,222),(358,258)]],tint=(196,122,84),mott=.02); PAINTED['neck']=np.zeros((H,W),np.float32)
    parts['neck']=nk
    parts['tail1']=behind(cut('tail1'),[(262,238),(300,232),(304,246),(262,262)],[[(262,238),(300,232)]])
    parts['tail2']=behind(cut('tail2'),[(258,250),(300,238),(304,256),(256,300),(240,300)],[[(252,300),(276,276),(304,256)]])
    # arms
    sleeve=[(274,250),(290,252),(299,268),(303,285),(300,305),(297,318),(293,330),(300,352,0),(290,440,0),(222,424,0),(223,417),(237,408),(247,395),(240,382),(220,377),(203,378),(194,378,0),(204,358,0),(222,347),(226,333),(238,318),(240,302),(250,280),(256,262)]
    parts['sleeve_l']=shave(P.part(sleeve)[0],6)
    fore=[(203,378),(220,377),(240,382),(247,395),(237,408),(223,417),(220,424,0),(60,450,0),(60,350,0),(95,350,0),(105,335,0),(119,337,0),(127,357,0),(134,375,0),(141,380,0),(150,378,0),(160,382,0),(172,389,0),(196,378,0)]
    fo=shave(P.part(fore,1.0)[0],3)
    parts['fore_l']=behind(fo,[(200,384),(240,374),(262,388),(262,408),(240,420),(200,424)],[],mott=.02)
    parts['hand_r']=cut('handL')
    p=cut('book'); p[...,3]*=1-P.mask(paths['handL'],2.5)[0]
    p=behind(p,[(503,300,0),(541,300,0),(534,316),(526,330),(516,322)],[],tint=(250,150,40),mott=.03)
    parts['book']=behind(p,[(478,421),(502,425),(522,416),(548,404),(548,365),(484,365)],[[(476,420),(500,425),(522,417),(549,403)],[(500,366),(494,424)],[(523,366),(519,418)]],mott=.03,dark=30,shade=.9)
    # the far sleeve is hidden by the book in the painting: the near one, turned over
    sl=parts['sleeve_l']; xs=np.where(sl[...,3]>10)[1]; x0,x1=xs.min(),xs.max(); f=np.zeros_like(sl)
    f[:,368:368+x1-x0+1]=sl[:,x0:x1+1][:,::-1]; f=cv2.warpAffine(f,np.float32([[1,0,0],[0,1,18]]),(W,H)); f[...,:3]*=.86; parts['sleeve_r']=f
    for n,o in parts.items():
        if hasattr(o,'seen'): PAINTED[n]=np.asarray(o.seen)
    return {n:np.asarray(o).copy() for n,o in parts.items()}
# From back to front, as tier1_idle has them.
ORDER='sleeve_r leg_l leg_r boot_l boot_r flap_l flap_r tail2 tail1 neck head skirt holster torso collar fore_l sleeve_l book hand_r'.split()

def fit(a,b):
    """The turn, size and shift that lays points a over points b, as well as it can."""
    a,b=np.array(a,float),np.array(b,float); ca,cb=a.mean(0),b.mean(0); x,y=a-ca,b-cb
    k=(x*y).sum()/(x**2).sum(); s=(x[:,0]*y[:,1]-x[:,1]*y[:,0]).sum()/(x**2).sum(); m=np.array([[k,-s],[s,k]]); t=cb-m@ca
    return np.float32(np.c_[m,t])
def moved(o,m):
    p=o.copy(); p[...,:3]*=p[...,3:]/255; p=cv2.warpAffine(p,m,(W,H),flags=cv2.INTER_CUBIC if np.hypot(*m[0,:2])>1 else cv2.INTER_AREA).clip(0,255)
    p[...,:3]=np.where(p[...,3:]>0,p[...,:3]*255/np.maximum(p[...,3:],1e-3),0).clip(0,255); return p
IDLE_MARKS=[(358,98),(406,93),(370,213),(244,115),(356,167),(389,171)]
HEADS=dict(
 grit=('tier1_cast',[(378,215),(421,215),(370,330),(263,220),(365,284),(396,288)],
   [(222,301),(240,304),(252,310),(263,307),(270,316),(280,326),(292,329),(299,320),(309,319),(313,333),(330,328),(342,323),(352,322),(362,329),(370,331),(378,330),(392,331),(400,330,0),(430,325,0),(460,300,0),(450,200,0),(400,160,0),(330,150,0),(250,200,0),(236,230,0),(215,250,0),(212,290,0)]),
 laugh=('tier1_victory',[(303,291),(338,288),(332,381),(225,328),(314,342),(341,342)],
   [(235,390),(250,397),(265,399),(273,400),(279,394),(294,393),(307,393),(324,397),(324,385),(332,382),(341,385),(349,378),(356,370,0),(372,366,0),(380,320,0),(370,280,0),(330,245,0),(270,245,0),(215,300,0),(215,370,0)]),
 wince=('tier1_hurt',[(217,147),(257,137),(240,260),(103,172),(222,220),(254,213)],
   [(134,277),(150,262),(160,252),(178,247),(192,252),(200,255),(214,259),(228,265),(240,261),(250,257),(262,248),(272,242),(280,238),(292,232,0),(320,226,0),(340,180,0),(310,120,0),(240,80,0),(160,85,0),(90,150,0),(80,230,0),(100,285,0),(125,285,0)]))
def heads():
    out={}
    for n,(src,marks,path) in HEADS.items():
        q=Pic(src); o=alone(q.part(path,1.0)[0]); 
        if n=='laugh': 
            o=behind(o,[(276,385),(324,385),(332,425),(276,425)],[[(294,385),(290,425)],[(324,386),(330,425)]],tint=(196,122,84),mott=.02); o=np.asarray(o)
        out['head_'+n]=moved(o,fit(marks,IDLE_MARKS))
    return out

# Joints of the throwing arm, as in hero.py.
SH,EL,HA=(280,272),(250,395),(165,418)
def over_axis(o,a,b):
    """Turns a part over across the line from a to b."""
    a=np.array(a,float); d=np.array(b,float)-a; d/=np.hypot(*d); m=2*np.outer(d,d)-np.eye(2); return moved(o,np.float32(np.c_[m,a-m@a]))
def more(parts):
    """The arm turned over, for reaching forward, and the hair at the back by itself."""
    m=poly([(300,372,0),(480,340,0),(500,470,0),(300,470,0)]); c=parts['sleeve_r'].copy(); c[...,3]*=m; parts['cuff_r']=c
    parts['arm_r']=parts['hand_r'].copy(); parts['hand_r'][...,3]*=poly([(482,340,0),(600,340,0),(600,460,0),(474,460,0)])
    parts['fore_f']=over_axis(parts['fore_l'],EL,HA); parts['sleeve_f']=over_axis(parts['sleeve_l'],SH,EL)
    line=[(284,140),(300,158),(296,172),(306,188),(300,206),(290,232)]
    back=poly([(*q,0) for q in line]+[(200,250,0),(200,140,0)]); wide=poly([(x+14,y,0) for x,y in line]+[(200,250,0),(200,140,0)])
    cap=np.zeros((H,W),np.float32); cap[:]=poly([(200,40,0),(300,40,0),(300,148,0),(276,150,0),(262,146,0),(200,146,0)])
    h=parts['head'].copy(); h[...,3]*=wide*(1-cap); parts['hair']=alone(h); parts['head'][...,3]*=1-back*(1-cap)
    return parts
CLUTCH=[(178,247),(160,252),(150,262),(134,278),(118,300,0),(95,340,0),(95,380,0),(110,406,0),(146,412,0),(168,402),(181,384),(200,370),(213,356),(215,366),(222,390),(230,404),(233,416),(240,430),
 (250,441),(265,447),(280,441),(296,434),(311,430),(326,421),(340,424,0),(384,426,0),(400,392,0),(392,362,0),(376,345),(359,338),(361,310),(362,303),(345,303),(323,310),(322,284),(307,291),(295,304),(284,322),
 (278,322),(280,306),(272,297),(249,291),(232,296),(222,306),(207,331),(193,340),(178,346),(180,335),(195,316),(205,282),(199,262),(192,252)]
def clutch():
    """Both arms around the book, from tier1_hurt, laid over the shoulders of tier1_idle."""
    q=Pic('tier1_hurt'); return moved(alone(q.part(CLUTCH,1.0)[0]),np.float32([[1,0,98],[0,1,10]]))
def faces(parts):
    """The same heads with other eyes and mouths."""
    def skin(o,area,color): m=cv2.GaussianBlur(poly(area),(0,0),.7)*(o[...,3]/255); o[...,:3]=o[...,:3]*(1-m[...,None])+np.array(color,np.float32)*m[...,None]
    def pen(o,pts,wide,color=(40,20,16)):
        big=np.zeros((H*4,W*4),np.uint8); p=smooth(pts,False); n=len(p)
        for i in range(n-1): cv2.line(big,tuple(int(v*4) for v in p[i]),tuple(int(v*4) for v in p[i+1]),255,max(1,round(4*wide*(.45+.55*np.sin(np.pi*(i+.5)/n)))),cv2.LINE_AA)
        m=cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)[...,None]/255; o[...,:3]=o[...,:3]*(1-m)+np.array(color,np.float32)*m
    b=parts['head'].copy()
    skin(b,[(343,163),(352,163.5),(363,166),(366,170),(364,174),(356,175.5),(349,173)],(226,166,122))
    skin(b,[(383,168),(393,166),(394.5,170),(393,175),(388,176.5),(383,175)],(222,158,114))
    pen(b,[(343,163.5),(348,169.5),(356,172.5),(365,171)],2.6); pen(b,[(383,173),(388,175),(394,170.5)],2.2); parts['head_blink']=b
    c=parts['head_grit'].copy()
    skin(c,[(359,192),(370,191),(381,195),(383,200),(379,205),(366,204),(360,199)],(240,184,138))
    pen(c,[(362,201.5),(367,198),(374,198),(380,202)],2.3); parts['head_cross']=c
    return parts
def all_props():
    o={}
    for i in range(3): o[f'gear{i}']=props.gear(12*i); o[f'star{i}']=props.gear(12*i,mark='*'); o[f'spin{i}']=props.gear(12*i,flat=.9,lean=0)
    o['gear_blur']=props.gear(0,blur=True); o['gear_dead']=props.gear(4,dead=True)
    for i in range(4): o[f'fire{i}']=props.flame(i/4); o[f'whirl{i}']=props.whirl(i/4)
    for i in range(3): o[f'puff{i}']=props.puff(i/2)
    for i in range(6): o[f'page{i}']=props.page((i+.5)/6)
    return o
def main():
    OUT.mkdir(exist_ok=True); some=sys.argv[1:]
    parts=build(); tuck(parts); parts.update(heads()); parts['clutch']=clutch(); more(parts); faces(parts); parts.update(all_props())
    for n,o in parts.items():
        if not some or n in some: save(o,OUT/(n+'.png'))
if __name__=='__main__': main()
