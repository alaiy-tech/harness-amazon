# solid_cut.py <pid> <work photo, e.g. 01>: for solid products whose cutout has pinholes (yarn, knits, glitter):
# lays the filled outline of each try/NN.jpg over the untouched photo, so nothing inside the product is lost.
import cv2,numpy as np,sys,glob,os
pid,ph=sys.argv[1],sys.argv[2]
for f in sorted(glob.glob(f"runs/batch/{pid}/try/[0-9][0-9].jpg")):
    n=f[-6:-4]; t=cv2.imread(f); r=cv2.imread(f"work/{pid}{int(n):05d}/{ph}.jpg"); r=cv2.resize(r,(1600,1600*r.shape[0]//r.shape[1]),interpolation=4)
    g=[cv2.cvtColor(i,6) for i in(t,r)]; o=cv2.SIFT_create(4000); (k1,d1),(k2,d2)=[o.detectAndCompute(i,None) for i in g]
    m=[a for a,b in cv2.BFMatcher().knnMatch(d2,d1,k=2) if a.distance<.75*b.distance]
    A,inl=cv2.estimateAffinePartial2D(np.float32([k2[i.queryIdx].pt for i in m]),np.float32([k1[i.trainIdx].pt for i in m]),ransacReprojThreshold=4) if len(m)>10 else (None,None)
    if A is None or inl.sum()<15: print(n,"no match"); continue
    w=cv2.warpAffine(r,A,(1600,1600),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    b=(t.min(axis=2)<247).astype("uint8"); b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((25,25)),borderValue=0); c,_=cv2.findContours(b,0,2); c=max(c,key=cv2.contourArea); q=np.zeros((1600,1600),"uint8"); cv2.drawContours(q,[c],-1,1,-1)
    q=cv2.morphologyEx(q,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61))); q=cv2.erode(q,np.ones((5,5))); al=cv2.GaussianBlur(q.astype("float32"),(0,0),1.2)[...,None]
    cv2.imwrite(f,(w*al+255*(1-al)).astype("uint8"),[1,94]); print(n,int(inl.sum()),end=" ")
