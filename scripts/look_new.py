# new products waiting for a review, six to a sheet, the first own photo large enough to read a maker's name: look_new.py <out.jpg> [ids already looked at]
import sys,json,glob
from PIL import Image,ImageDraw
skip = set(" ".join(sys.argv[2:]).split()); L=[]
for f in sorted(glob.glob("runs/batch/10*/state.json")):
    s=json.load(open(f)); q=s["pid"]
    if s["stage"]=="photographed" and q[-6:] not in skip and q not in skip:
        try: x=json.load(open(f"runs/batch/{q}/photos.json"))
        except Exception: continue
        P=json.load(open(f"runs/batch/{q}/packet.json")); L.append((q,s["batch"],P["title"],[v for v in x if v["photos"]]))
for q,b,t,x in L: print(q,b,len(x),t[:90])
W=Image.new("RGB",(1980,1320),"white"); D=ImageDraw.Draw(W)
for n,(q,b,t,x) in enumerate(L[:6]):
    X,Y=n%3*660,n//3*660; own=[v["photos"][0] for v in x]; more=[p for p in x[0]["photos"][1:4]] if x else []
    if own: W.paste(Image.open(own[0]).convert("RGB").resize((480,480)),(X,Y))
    for i,p in enumerate(own[1:9]+more):
        im=Image.open(p).convert("RGB").resize((160,160)); W.paste(im,(X+490,Y+i*165) if i<3 else (X+(i-3)%4*165,Y+490) ) if i<7 else None
    D.text((X+5,Y+5),q[-6:],fill="red",font_size=30)
W.save(sys.argv[1],quality=88)
