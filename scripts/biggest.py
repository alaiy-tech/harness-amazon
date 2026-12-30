# keeps only the largest object on a white photo (drops measuring arrows, figures); writes mine.json with pad mains
import json,sys,os,cv2,numpy as np
p=sys.argv[1]; d=f"runs/batch/{p}/"; q=json.load(open(d+"spec.json" if os.path.exists(d+"spec.json") else d+"spec.1.json")); T=[]; done={}
for g in [*(q.get("shared") or {}).values(),*q["variants"].values()]:
    f=g.get("photo")
    if not f or "{" in f: continue
    f=f if "/" in f else f"{os.getcwd()}/work/{p}/clean/{f}"
    if f not in done:
        a=cv2.imread(f); g0=(a.min(2)<243).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(g0); sm=np.isin(l,[i for i in range(1,n) if st[i][4]<.03*st[1:,4].max()]); sm=cv2.dilate(sm.astype(np.uint8),np.ones((5,5)))>0; a[sm&(l!=1+int(np.argmax(st[1:,4])))]=255; m=(a.min(2)<243).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5))); z=max(9,a.shape[0]//60)|1; e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(z,z)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7))); c,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); m=np.zeros_like(m); cv2.drawContours(m,c,-1,1,-1); full=m; m=cv2.morphologyEx(m,cv2.MORPH_OPEN,e); n,l,st,_=cv2.connectedComponentsWithStats(m)
        i=1+int(np.argmax(st[1:,4])); s=cv2.dilate((l==i).astype(np.uint8),np.ones((5,5)))&full; c,_=cv2.findContours(s,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); k=np.zeros(m.shape,np.uint8); cv2.drawContours(k,[max(c,key=cv2.contourArea)],-1,1,-1)
        w=cv2.GaussianBlur(cv2.dilate(k,np.ones((3,3))).astype(np.float32),(0,0),1)[...,None]; o=f.rsplit(".",1)[0]+"_one.jpg"; r=(a*w+255*(1-w)).astype(np.uint8); cv2.imwrite(o,r,[1,96]); done[f]=o; T.append(cv2.resize(r,(380,380)))
    g["photo"]=done[f]; g["main"]={"mode":"pad"}
json.dump(q,open(d+"mine.json","w"),ensure_ascii=False)
while len(T)%5: T.append(np.full_like(T[0],255))
cv2.imwrite("runs/batch/_biggest.jpg",np.vstack([np.hstack(T[i:i+5]) for i in range(0,len(T),5)]))
