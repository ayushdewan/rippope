"""Paints in what a part hides: every hidden pixel is taken from the part's own paint, so checks stay checks and folds stay folds."""
import numpy as np, cv2
from scipy.spatial import cKDTree
def _patches(im,ys,xs,r):
    o=np.arange(-r,r+1);oy,ox=np.meshgrid(o,o,indexing='ij')
    return im[ys[:,None]+oy.ravel(),xs[:,None]+ox.ravel()].reshape(len(ys),-1)
def fill(rgb,known,hole,r=4,levels=3,iters=6,seed=1):
    """rgb HxWx3; known, hole: bool. Returns rgb with the hole painted."""
    ys,xs=np.where(known|hole);p=r*2+8;y0,y1,x0,x1=max(0,ys.min()-p),ys.max()+p,max(0,xs.min()-p),xs.max()+p
    R=rgb[y0:y1,x0:x1].copy();K=known[y0:y1,x0:x1];H=hole[y0:y1,x0:x1]&~K
    u=(np.dstack([R*K[...,None]]).clip(0,1)*255).astype(np.uint8)
    cur=None
    for l in range(levels-1,-1,-1):
        s=2**l;sz=(max(8,R.shape[1]//s),max(8,R.shape[0]//s))
        w=cv2.resize(K.astype(np.float32),sz,interpolation=cv2.INTER_AREA)
        c=cv2.resize(R*K[...,None],sz,interpolation=cv2.INTER_AREA)/np.maximum(w,1e-3)[...,None]
        k=w>.95;h=cv2.resize((H|K).astype(np.float32),sz,interpolation=cv2.INTER_AREA)>.02;h&=~k
        dom=k|h
        if cur is None:
            near=cv2.inpaint((c.clip(0,1)*255).astype(np.uint8),(~k).astype(np.uint8),3,cv2.INPAINT_TELEA).astype(np.float32)/255;im=np.where(k[...,None],c,near)
        else: im=np.where(k[...,None],c,cv2.resize(cur,sz,interpolation=cv2.INTER_LINEAR))
        im=np.pad(im,((r,r),(r,r),(0,0)),mode='edge').astype(np.float32);k=np.pad(k,r);h=np.pad(h,r);
        full=cv2.erode(k.astype(np.uint8),np.ones((2*r+1,)*2,np.uint8),borderValue=0)>0
        if full.sum()<50: full=cv2.erode(k.astype(np.uint8),np.ones((r+1,)*2,np.uint8),borderValue=0)>0
        full[:r]=full[-r:]=False;full[:,:r]=full[:,-r:]=False
        sy,sx=np.where(full);hy,hx=np.where(h);q=(hy>=r)&(hy<h.shape[0]-r)&(hx>=r)&(hx<h.shape[1]-r);hy,hx=hy[q],hx[q]
        if not len(hy) or not len(sy): cur=im[r:-r,r:-r];continue
        src=_patches(im,sy,sx,r);mu=src.mean(0);_,_,vt=np.linalg.svd(src[np.random.default_rng(seed).permutation(len(src))[:3000]]-mu,full_matrices=False);vt=vt[:18].T
        tree=cKDTree((src-mu)@vt);o=np.arange(-r,r+1);oy,ox=[a.ravel() for a in np.meshgrid(o,o,indexing='ij')]
        g=np.exp(-(oy**2+ox**2)/(2*(r*.6)**2))
        for _ in range(iters if l else 3):
            _,i=tree.query((_patches(im,hy,hx,r)-mu)@vt,workers=2)
            acc=np.zeros_like(im);ww=np.zeros(im.shape[:2],np.float32)
            for a,b,gg in zip(oy,ox,g):
                np.add.at(acc,(hy+a,hx+b),im[sy[i]+a,sx[i]+b]*gg);np.add.at(ww,(hy+a,hx+b),gg)
            v=h&(ww>0);im[v]=(acc[v]/ww[v][:,None])
        # the last step copies instead of mixing, so that the paint stays as sharp as beside it
        if l==0:
            _,i=tree.query((_patches(im,hy,hx,r)-mu)@vt,workers=2);z=im.copy();z[hy,hx]=.6*im[sy[i],sx[i]]+.4*im[hy,hx];im=z
        cur=im[r:-r,r:-r]
    out=rgb.copy();q=H;out[y0:y1,x0:x1][q]=cur[q];return out
