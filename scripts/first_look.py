# first_look.py <batch>: one picture (runs/batch/first-<batch>.jpg) of the products not yet cleaned, to drop the hopeless ones before any work.
# Each product is shown once. To drop one: set "stage": "dropped" and "why" in its state.json while its stage is still "sourced".
import json,glob,sys
from PIL import Image,ImageDraw
b=sys.argv[1]; S=[]; SEEN=f"runs/batch/first-{b}.json"
try: seen=json.load(open(SEEN))
except Exception: seen=[]
for f in sorted(glob.glob("runs/batch/1*/state.json")):
    s=json.load(open(f))
    if s["stage"]=="sourced" and s["batch"]==b and s["pid"] not in seen: S.append(s["pid"])
json.dump(seen+S,open(SEEN,"w"))
if not S: sys.exit("nothing new")
W,H,C=380,250,4; im=Image.new("RGB",(W*C,H*((len(S)+C-1)//C)),"white"); d=ImageDraw.Draw(im)
for i,p in enumerate(S):
    x,y=i%C*W,i//C*H
    for j,n in enumerate(("variants","gallery")):
        try: t=Image.open(f"runs/batch/{p}/{n}.jpg").convert("RGB")
        except Exception: continue
        t=t.crop((0,0,t.width,min(t.height,int(t.width*1.25)))); t.thumbnail((W//2-4,H-20)); im.paste(t,(x+j*W//2,y+16))
    d.text((x+3,y+2),f"{i+1}  {p}",fill="red",font_size=13)
    k=json.load(open(f"runs/batch/{p}/packet.json")); print(i+1,p,len(k["variants"]),k["title"][:85],"|",k.get("brand_field"),sorted({v["asp"] for v in k["variants"]})[:2],k["variants"][0]["weight_g"])
im.save(f"runs/batch/first-{b}.jpg",quality=85)
