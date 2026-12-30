# refill_print.py <product id> <NN...>: puts back white or pale print that try_mains cut out as background, from the
# variant's own first photo; the neck or strap loop stays open. Overwrites runs/batch/<pid>/try/NN.jpg.
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path[:0] = ["."]
from harness import images


def put(p,v,w):
    f=f"runs/batch/{p}/try/{v:02d}.jpg"; cv2.imwrite(f,w,[1,94]); print(p,v,images.qa_main(Path(f)))


def refill(p,v,loop=6000):
    # put back the print the cutout took for background; the largest hole (the neck loop) stays open
    t=cv2.imread(f"runs/batch/{p}/try/{v:02d}.jpg"); a=cv2.imread(f"work/{p}{v:05d}/01.jpg"); O=cv2.ORB_create(6000)
    k1,d1=O.detectAndCompute(a,None); k2,d2=O.detectAndCompute(t,None); m=sorted(cv2.BFMatcher(cv2.NORM_HAMMING,True).match(d1,d2),key=lambda x:x.distance)[:800]
    M,_=cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]),np.float32([k2[x.trainIdx].pt for x in m]),ransacReprojThreshold=3)
    A=cv2.warpAffine(a,M,(t.shape[1],t.shape[0]),flags=cv2.INTER_CUBIC,borderValue=(255,)*3)
    b=(t.min(axis=2)<248).astype("uint8"); n,l,s,_=cv2.connectedComponentsWithStats(b); b=(l==1+s[1:,4].argmax()).astype("uint8")
    big=cv2.morphologyEx(b,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(61,61)))
    n,l,s,_=cv2.connectedComponentsWithStats(1-b); hole=np.zeros_like(b)
    for i in range(1,n):
        x,y,w,h,ar=s[i]
        if x>0 and y>0 and x+w<t.shape[1] and ar>loop and y<800: hole[l==i]=1
    f=np.where((big==1)&(hole==0),1,0).astype("uint8"); f=cv2.erode(f,np.ones((3,3))); al=cv2.GaussianBlur(f*255,(5,5),0)[...,None]/255.
    put(p,v,(A*al+255*(1-al)).astype("uint8"))


if __name__=="__main__":
    for v in sys.argv[2:]: refill(sys.argv[1],int(v))
