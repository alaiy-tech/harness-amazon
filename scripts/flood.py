# flood.py : cut out products photographed on near-white by filling the background from seeds; keeps white parts of the product
import cv2,numpy as np
R="runs/batch/1010000"
def frame(a):
    m=a.min(2)<250; y,x=np.where(m); a=a[y.min():y.max()+1,x.min():x.max()+1]; r=1430/max(a.shape[:2]); a=cv2.resize(a,None,fx=r,fy=r,interpolation=cv2.INTER_CUBIC); c=np.full((1600,1600,3),255,np.uint8); Y=(1600-a.shape[0])//2;X=(1600-a.shape[1])//2; c[Y:Y+a.shape[0],X:X+a.shape[1]]=a; return c
def flood(src,box=(0,0,1,1),seeds=(),t=8,keep=1,close=0):
    a=cv2.imread(src); H,W=a.shape[:2]; a=a[int(box[1]*H):int(box[3]*H),int(box[0]*W):int(box[2]*W)]; 
    if a.shape[1]<900: a=cv2.resize(a,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    H,W=a.shape[:2]; m=np.zeros((H+2,W+2),np.uint8); g=a.copy()
    P=[(3,3),(W-4,3),(3,H-4),(W-4,H-4)]+[(int(x*W),int(y*H)) for x,y in seeds]
    for p in P: cv2.floodFill(g,m,p,(0,0,0),(t,)*3,(t,)*3,cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE|(255<<8))
    k=(m[1:-1,1:-1]==0).astype("uint8"); k=cv2.morphologyEx(k,cv2.MORPH_OPEN,np.ones((3,3)))
    n,l,s,_=cv2.connectedComponentsWithStats(k); o=1+s[1:,4].argsort()[::-1][:keep]; k=np.isin(l,o).astype("uint8"); 
    if close: k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(close,close)))
    f=cv2.GaussianBlur(k*255,(3,3),0)[...,None]/255.; return frame((a*f+255*(1-f)).astype("uint8"))
def save(p,v,o): cv2.imwrite(R+f"{p}/try/{v:02d}.jpg",o,[1,95]); return cv2.resize(o,(400,400))
def sheet(T,n=6):
    while len(T)%n: T.append(T[0]*0+255)
    cv2.imwrite("/tmp/claude-0/s/038725744701/scratchpad/z2.jpg",np.vstack([np.hstack(T[i:i+n]) for i in range(0,len(T),n)]))
