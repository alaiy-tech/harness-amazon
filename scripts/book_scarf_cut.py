# Pale printed scarf photographed over a book: blank the book (poly), close the print into one outline. Edit the calls below, look at each result.
import cv2,numpy as np,sys
def pale(p,v,poly,sat=22,dark=205,c=61,n="01"):
    b=cv2.resize(cv2.imread(f"work/1010000{p}{v:05d}/{n}.jpg"),(1600,1600),interpolation=cv2.INTER_CUBIC)
    k=np.zeros((1600,1600),np.uint8); cv2.fillPoly(k,[np.int32([(x*1600,y*1600) for x,y in poly])],1)
    h=cv2.cvtColor(cv2.GaussianBlur(b,(0,0),2),cv2.COLOR_BGR2HSV)
    m=((h[...,1]>sat)|(h[...,2]<dark)).astype(np.uint8); m[k>0]=0
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)))
    e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(c,c)); m=cv2.copyMakeBorder(m,99,99,99,99,cv2.BORDER_CONSTANT)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,e); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))[99:-99,99:-99]
    cs=cv2.findContours(m,0,2)[0]; m=np.zeros_like(m); cv2.drawContours(m,[max(cs,key=cv2.contourArea)],-1,1,-1); m[k>0]=0
    al=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))).astype(np.float32),(0,0),1.3)[...,None]
    ys,xs=np.where(m); q=(b*al+255*(1-al)).astype(np.uint8)[ys.min():ys.max()+1,xs.min():xs.max()+1]
    r=1400/max(q.shape[:2]); q=cv2.resize(q,None,fx=r,fy=r); h,w=q.shape[:2]; o=np.full((1600,1600,3),255,np.uint8)
    o[(1600-h)//2:(1600-h)//2+h,(1600-w)//2:(1600-w)//2+w]=q; cv2.imwrite(f"runs/batch/1010000{p}/try/{v:02d}.jpg",o,[1,95])
if __name__=="__main__":
    for v in range(1,7): pale("827606",v,[(0,0),(.36,0),(.31,.1),(.25,.19),(.17,.32),(.11,.46),(.07,.62),(.065,.8),(0,.8)])
    for v in range(1,7): pale("827845",v,[(0,0),(.36,0),(.31,.1),(.235,.22),(.15,.38),(.095,.52),(.082,.66),(.07,.9),(0,.9)])
