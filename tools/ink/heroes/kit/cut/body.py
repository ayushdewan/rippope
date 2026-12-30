"""The bodies of the three other poses, without head and arms, and whole beneath them."""
import sys,os;sys.path.insert(0,os.path.dirname(__file__))
from parts import *
from scipy.interpolate import RBFInterpolator
V0=dict(vlt=(307,376),vlb=(301,424),vrt=(327,362),vrb=(323,407),b1=(365,387),b2=(370,411),b3=(373,436),b4=(376,459),cl=(330,431),cb=(352,460),cr=(363,440),hl=(270,461),ht=(357,490),hr=(400,490),hs=(407,475),
 buck=(355,350),buck2=(350,368),coll=(260,297),colr=(337,298),lap=(278,335),bc=(361,378),br=(367,357),v=(342,357),shl=(227,322),ahl=(273,363),ahb=(257,402),side=(235,403),ahr=(365,337),ahr2=(382,353),rs=(392,407),strap=(348,318))
CASTP=dict(vlt=(250,380),vlb=(237,431),vrt=(274,369),vrb=(265,418),b1=(305,401),b2=(307,421),b3=(308,441),b4=(311,462),cl=(262,439),cb=(283,468),cr=(299,447),hl=(197,460),ht=(285,499),hr=(333,490),hs=(357,465),
 buck=(312,357),buck2=(299,373),coll=(223,280),colr=(307,282),shl=(180,300),ahb=(200,392),side=(186,388),ahr=(333,325),rs=(340,410))
HURTP=dict(vlt=(253,330),vlb=(248,380),vrt=(281,318),vrb=(272,364),b1=(318,325),b2=(329,351),b3=(336,375),b4=(345,400),cl=(284,373),cb=(315,402),cr=(329,382),hl=(220,410),ht=(313,440),hr=(370,437),hs=(377,420),
 coll=(187,223),lap=(227,262),bc=(310,313),br=(314,279),v=(268,263),strap=(290,232),ahr=(333,267),ahr2=(357,327),rs=(362,360),side=(200,358),ahl=(217,290))
NECK=dict(CAST=[(228,288),(233,262),(272,262),(286,284),(284,300),(262,300)],VIC=[(266,290),(262,262),(300,262),(317,282),(316,296),(300,292)],HURT=[(196,226),(200,205),(238,205),(256,222),(256,240),(240,240)])
REM=dict(CAST=['head','upper_n','cuff_n','fore_n','upper_f','cuff_f','fore_f','grip','shaft'],VIC=['head','upper_n','cuff_n','fore_n','upper_f','cuff_f','fore_f','grip'],HURT=['head','upper_n','cuff_n','fore_n','upper_f','cuff_f','fore_f'])
# where the figure goes on under the arms; staff and orb are left out by their places
SHAPE=dict(CAST=[(183,300),(205,288),(224,278),(262,300),(310,282),(334,304),(338,330),(336,384),(345,400),(357,440),(357,470),(200,470),(196,455),(222,440),(222,420),(197,392),(187,360),(181,330)],
 HURT=[(180,238),(190,222),(240,240),(262,214),(284,208),(298,232),(316,258),(334,288),(346,325),(358,365),(222,412),(214,392),(196,362),(214,330),(218,300),(205,258)],VIC=None)
OUTSIDE=dict(CAST=[[(300,0),(688,0),(688,500),(430,500),(372,528),(352,470),(345,390),(333,300),(306,260),(330,230)]],HURT=[[(320,0),(688,0),(688,1024),(520,1024),(480,560),(415,460),(405,415),(418,352),(430,300),(330,200)]],
 VIC=[[(0,0),(226,0),(236,170),(205,225),(205,270),(150,300),(0,460)],[(425,0),(688,0),(688,560),(446,560),(432,500),(420,400)]])
def body(b):
    a=load(SRC[b]);h,w=a.shape[:2];arms=np.maximum.reduce([M(b,k) for k in REM[b]]);rgb=a[...,:3].copy();al=a[...,3].copy()
    out=np.zeros((h,w),bool)
    for q in OUTSIDE[b]: out|=poly(q)
    grown=cv2.GaussianBlur(cv2.dilate(arms,np.ones((3,3))),(0,0),1.0);t=np.clip(grown*1.7,0,1)
    hid=np.zeros((h,w),bool)
    if SHAPE[b]:
        p=CASTP if b=='CAST' else HURTP;ks=list(p)
        f=RBFInterpolator(np.float32([p[k] for k in ks]),np.float32([V0[k] for k in ks]),kernel='thin_plate_spline',smoothing=2)
        sh=poly(SHAPE[b]);ys,xs=np.where(sh);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
        yy,xx=np.mgrid[y0:y1,x0:x1];g=f(np.stack([xx.ravel(),yy.ravel()],1).astype(np.float32)).reshape(y1-y0,x1-x0,2).astype(np.float32)
        vt=np.asarray(Image.open(f'{OUT}/vic_torso.png')).astype(np.float32)/255
        z=cv2.remap(vt,g[...,0],g[...,1],cv2.INTER_CUBIC).clip(0,1);full=np.zeros_like(a);full[y0:y1,x0:x1]=z
        hid=sh&(t>.02)&(full[...,3]>.6)
        soft=cv2.GaussianBlur(hid.astype(np.float32),(0,0),.8)
        rgb=np.where(hid[...,None],rgb*(1-t[...,None])+full[...,:3]*t[...,None],rgb)
    al=np.where(hid,np.maximum(al,t),al*(1-np.clip(arms*1.05,0,1)))
    al[out]=0
    j=(M(b,'head')>.02)&poly(NECK[b]);rgb[j]=[.60,.35,.25];al[j]=1
    if b=='CAST':
        s=cv2.dilate(M(b,'shaft'),np.ones((5,5)))>.02;k=(al>.98)&~s&poly([(330,470),(400,440),(420,560),(380,640),(280,640),(260,520)])
        ins=s&poly([(325,470),(356,470),(359,500),(368,522),(352,560),(330,600),(290,600)]);rgb=fill(rgb,k,ins);al[ins]=1
        al[s&~ins]=0
    n,lab,st,_=cv2.connectedComponentsWithStats((al>.3).astype(np.uint8));al*=cv2.dilate((lab==1+st[1:,4].argmax()).astype(np.uint8),np.ones((3,3)))
    o=(np.dstack([rgb,al]).clip(0,1)*255+.5).astype(np.uint8);o[o[...,3]==0]=0;Image.fromarray(o).save(f'{OUT}/{b.lower()}_body.png');print(b,int(hid.sum()))
if __name__=='__main__':
    for b in sys.argv[1:] or ['CAST','VIC','HURT']: body(b)
