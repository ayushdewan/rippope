import sys,os,json;sys.path.insert(0,os.path.dirname(__file__))
from live import *
from fill import fill
import spec
OUT=os.path.join(os.path.dirname(__file__),'..','parts');os.makedirs(OUT,exist_ok=True)
SRC=dict(IDLE='tier1_idle',VIC='tier1_victory',CAST='tier1_cast',HURT='tier1_hurt')
_m={}
def M(b,k,grow=1.5):
    if (b,k) not in _m: _m[b,k]=mask(SRC[b],getattr(spec,b)[k],grow)[0]
    return _m[b,k]
def poly(pts):
    m=np.zeros((1024,688),np.uint8);cv2.fillPoly(m,[np.array(pts,np.int32)],1);return m>0
# part: parts in front that are taken away, [(part in front, how far to go on under it)], extra hidden shape, solid paint only
P={
('IDLE','head'):([],[],None,0),('VIC','head'):([],[],None,1),('CAST','head'):([],[],None,0),('HURT','head'):([],[],None,0),
('IDLE','fore_n'):([],[('cuff_n',20)],None,1),('IDLE','cuff_n'):(['fore_n'],[],None,0),('IDLE','upper_n'):(['cuff_n'],[('cuff_n',14)],None,0),
('IDLE','upper_f'):(['fore_n','cuff_f'],[('cuff_f',12)],[(352,322),(338,288),(337,254),(349,235),(367,230),(386,241),(399,266),(408,300),(413,335)],0),('IDLE','cuff_f'):(['fore_f'],[],None,0),('IDLE','fore_f'):(['grip'],[('cuff_f',18),('grip',12)],None,0),('IDLE','grip'):([],[],None,0),
('IDLE','staff'):(['grip','fore_f'],[],None,1),
('IDLE','scroll'):([],[],None,0),('IDLE','apron'):(['scroll'],[],[(202,440),(210,414),(230,398),(262,391),(330,389),(372,393),(382,430),(330,440)],0),
('IDLE','tail_n'):(['scroll','leg_n','apron'],[('scroll',60),('leg_n',26),('apron',26)],None,0),('IDLE','tail_f'):(['leg_f','apron'],[('leg_f',22),('apron',22)],None,0),
('IDLE','leg_n'):(['apron','scroll','boot_n'],[('boot_n',12)],[(150,650),(178,567),(196,440),(318,440),(312,560),(262,640),(214,706),(180,700)],0),
('IDLE','leg_f'):(['apron','boot_f'],[('boot_f',12)],[(380,440),(286,440),(292,560),(316,640),(340,718),(385,712)],0),
('IDLE','boot_n'):([],[],None,0),('IDLE','boot_f'):([],[],None,0),
('IDLE','torso'):(['head','fore_n','cuff_n','upper_n'],[],None,0),
('VIC','torso'):(['head'],[('head',34)],None,0),
('VIC','upper_n'):(['cuff_n','torso'],[('cuff_n',12)],None,0),('VIC','cuff_n'):(['fore_n'],[],None,0),('VIC','fore_n'):([],[('cuff_n',16)],None,0),
('VIC','upper_f'):(['cuff_f','torso'],[('cuff_f',12),('torso',26)],None,0),('VIC','cuff_f'):(['fore_f'],[],None,0),('VIC','fore_f'):(['grip'],[('cuff_f',16),('grip',10)],None,0),('VIC','grip'):([],[],None,0),
('CAST','upper_n'):(['head','cuff_n'],[('cuff_n',12)],None,0),('CAST','cuff_n'):(['fore_n','head'],[('head',10)],None,0),('CAST','fore_n'):(['head'],[('cuff_n',16)],None,0),
('CAST','upper_f'):(['cuff_f'],[('cuff_f',12)],[(334,305),(300,312),(300,372),(336,384)],0),('CAST','cuff_f'):(['fore_f'],[],None,0),('CAST','fore_f'):(['grip'],[('cuff_f',16),('grip',10)],None,0),('CAST','grip'):([],[],None,0),
('HURT','upper_n'):(['cuff_n','head'],[('cuff_n',12)],None,0),('HURT','cuff_n'):(['fore_n'],[],None,0),('HURT','fore_n'):([],[('cuff_n',9)],None,0),('HURT','upper_f'):(['fore_f','fore_n','cuff_f'],[('fore_n',8),('cuff_f',12)],[(289,212),(300,235),(318,262),(340,300),(352,350),(361,383),(346,380),(333,330),(316,290),(298,262),(284,235),(281,215)],0),('HURT','cuff_f'):(['fore_f'],[],None,0),('HURT','fore_f'):([],[],[(377,377),(378,350),(394,340),(410,352)],0),
}
TIE=[((307,376),(268,278)),((301,424),(257,325)),((327,362),(292,263)),((323,407),(284,313)),((365,387),(328,298)),((370,411),(337,340)),((373,436),(340,367)),((376,459),(342,393)),
 ((330,431),(292,360)),((352,460),(317,392)),((363,440),(329,370)),((270,461),(214,399)),((357,490),(317,433)),((235,403),(231,310)),((268,440),(215,372)),((273,363),(236,257)),((385,367),(357,322)),((395,437),(359,372)),((407,475),(377,408)),((333,326),(303,238))]
def torso(a,m):
    # The arm hides the middle of the waistcoat. The victory picture shows it, so it is bent to fit there.
    from scipy.interpolate import RBFInterpolator
    f=RBFInterpolator(np.float32([q for _,q in TIE]),np.float32([p for p,_ in TIE]),kernel='thin_plate_spline',smoothing=2)
    x0,y0,x1,y1=205,240,385,440;yy,xx=np.mgrid[y0:y1,x0:x1];g=f(np.stack([xx.ravel(),yy.ravel()],1).astype(np.float32)).reshape(y1-y0,x1-x0,2).astype(np.float32)
    v=load('tier1_victory');w=cv2.remap(v,g[...,0],g[...,1],cv2.INTER_CUBIC).clip(0,1);full=np.zeros_like(a);full[y0:y1,x0:x1]=w
    shape=poly(np.round(path(SRC['IDLE'],[p if len(p)>2 else snap(SRC['IDLE'],p) for p in spec.IDLE['torso']])).astype(int))
    arms=np.maximum.reduce([M('IDLE',k) for k in('fore_n','cuff_n','upper_n')])
    arms=cv2.GaussianBlur(cv2.dilate(arms,np.ones((3,3))),(0,0),1.2);t=np.clip(arms*1.6,0,1)[...,None]
    rgb=a[...,:3]*(1-t)+full[...,:3]*t
    # the neck goes on under the jaw
    neck=poly([(248,160),(258,136),(294,136),(299,168),(304,181),(285,174),(262,152)])
    j=(M('IDLE','head')>.02)&neck;d=np.array([.62,.36,.26]);rgb[j]=d
    s=cv2.GaussianBlur((shape|j).astype(np.float32),(0,0),.8);al=np.where(arms>.02,1,a[...,3])*s;al=np.where(j,1,al)
    # its left side was hidden too, and needs its line
    q=cv2.distanceTransform((shape|j).astype(np.uint8),cv2.DIST_L2,5);ink=np.clip((3.4-q)/1.4,0,1)*(cv2.dilate(M('IDLE','cuff_n'),np.ones((9,9)))>.02)*(al>0)
    rgb=rgb*(1-ink[...,None])+np.array([.09,.06,.05])*ink[...,None]
    return rgb,al*(1-np.where(j,0,M('IDLE','head')))
def one(key):
    b,k=key;
    if key==('IDLE','torso'):
        rgb,m=torso(load(SRC[b]),None);out=(np.dstack([rgb,m]).clip(0,1)*255+.5).astype(np.uint8);out[out[...,3]==0]=0;Image.fromarray(out).save(f'{OUT}/idle_torso.png');return 'idle_torso',0
    front,under,extra,solid=P[key];a=load(SRC[b]);m=M(b,k).copy()
    for f in front: m*=1-M(b,f)
    al=a[...,3]
    if solid: al=np.clip((al-.62)/.3,0,1)
    m=m*al
    if key==('VIC','head'):
        # pale pink light, not hair
        c=a[...,:3];pale=(c.min(-1)>.42)&(c[...,0]>.75)&(np.arange(688)[None]<236)&(np.arange(1024)[:,None]<262);m*=1-cv2.GaussianBlur(cv2.dilate(pale.astype(np.float32),np.ones((3,3))),(0,0),.7)
    # loose crumbs belong to a neighbour
    n,lab,st,_=cv2.connectedComponentsWithStats((m>.3).astype(np.uint8));big=st[1:,4].max();keep=np.isin(lab,[i for i in range(1,n) if st[i,4]>=max(60,big*.01)]);m*=cv2.dilate(keep.astype(np.uint8),np.ones((3,3)))
    hid=np.zeros(m.shape,bool);body=m>.5
    for f,r in under: hid|=(cv2.dilate(body.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,)*2))>0)&(M(b,f)>.02)
    if extra: hid|=poly(extra)
    rgb=a[...,:3].copy();hid&=m<.98
    if k=='staff':
        # the shaft goes on under the hand
        g=poly([(546,306),(567,306),(551,374),(530,374)]);yy,xx=np.where(g&(m<.98));sy,sx=yy+52,xx-.192*52
        c=cv2.remap(a,sx.astype(np.float32)[None],sy.astype(np.float32)[None],cv2.INTER_CUBIC)[0];rgb[yy,xx]=c[:,:3];m[yy,xx]=np.maximum(m[yy,xx],c[:,3]);hid[:]=False
    if hid.any():
        whole=cv2.morphologyEx((body|hid).astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))>0;hid|=whole&~body
        inner=cv2.erode((m>.98).astype(np.uint8),np.ones((3,3),np.uint8))>0 
        src=(m>.98)|((M('IDLE','upper_n')>.98)&(M('IDLE','cuff_n')<.02) if key==('IDLE','upper_f') else False);rgb=fill(rgb,src,hid);both=(body|hid)
        # an ink line round the part that was hidden
        d=cv2.distanceTransform(np.pad(both,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1];ink=np.clip((3.6-d)/1.4,0,1)*hid
        rgb=rgb*(1-ink[...,None])+np.array([.09,.06,.05])*ink[...,None]
        ha=cv2.GaussianBlur(hid.astype(np.float32),(0,0),.7);m=np.maximum(m,np.where(hid,1,ha*(body|hid)))
    if key==('IDLE','fore_n'):
        # the light of the orb left a pale rim on the fingers
        d=cv2.distanceTransform((m>.5).astype(np.uint8),cv2.DIST_L2,5);t=np.clip((2.8-d)/1.6,0,1)*(np.arange(688)[None]>336);rgb=rgb*(1-t[...,None]*.85)+np.array([.16,.04,.04])*t[...,None]*.85
    yy,xx=np.mgrid[0:1024,0:688].astype(np.float32);ink=np.array([.09,.06,.05])
    if key==('HURT','fore_f'):
        # an ink tail of the staff that he let go of, below the knuckle
        m=np.where((xx>478)&(yy>481),0,m);d=np.abs(yy-(482-(xx-471)*.12));t=np.clip(1.8-d,0,1)*((xx>470)&(xx<485))*(m>0);rgb=rgb*(1-t[...,None])+ink*t[...,None]
    if key==('IDLE','staff'):
        # a scrap of the thumb beside the shaft
        e=xx-(564-(yy-296)*.236);r=(yy>303)&(yy<325);m=np.where(r&(e>.5),np.clip(1.5-e,0,1)*m,m);t=np.clip(1.6-np.abs(e+.4),0,1)*r;rgb=rgb*(1-t[...,None])+ink*t[...,None]
    if key==('VIC','upper_f'):
        # a round shoulder under the waistcoat, so that no corner looks out when the arm comes down
        far=np.hypot(xx-374,yy-334)-37;left=((xx-350)*45-(yy-310)*40)<0;cut=left&(far>0);m=np.where(left,np.clip(.5-far,0,1)*m,m)
        t=np.clip(2.2-np.abs(far+1),0,1)*left*(m>0);rgb=rgb*(1-t[...,None])+ink*t[...,None]
    out=(np.dstack([rgb,m]).clip(0,1)*255+.5).astype(np.uint8);out[out[...,3]==0]=0
    Image.fromarray(out).save(f'{OUT}/{b.lower()}_{k}.png');return f'{b.lower()}_{k}',int(hid.sum())
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    ks=[k for k in P if len(sys.argv)<2 or f'{k[0].lower()}_{k[1]}' in sys.argv[1:]]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one,ks): print(*r)
