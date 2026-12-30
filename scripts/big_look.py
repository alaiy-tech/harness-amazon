# big_look.py <batch> [skip]: products not yet cleaned, 5 photos each at 230 px (gallery sheet), to see maker's names before cleaning.
import json,glob,sys
from PIL import Image,ImageDraw
b=sys.argv[1]; k0=int(sys.argv[2]) if len(sys.argv)>2 else 0; S=[]
for f in sorted(glob.glob("runs/batch/1*/state.json")):
    s=json.load(open(f))
    if s["stage"]=="sourced" and s["batch"]==b: S.append(s["pid"])
S=S[k0:k0+16]; W,H,C=800,420,2; im=Image.new("RGB",(W*C,H*((len(S)+C-1)//C)),"white"); d=ImageDraw.Draw(im)
for i,p in enumerate(S):
    x,y=i%C*W,i//C*H; t=Image.open(f"runs/batch/{p}/gallery.jpg").convert("RGB"); t.thumbnail((W-10,H-18)); im.paste(t,(x,y+16)); d.text((x+3,y+1),p,fill="red",font_size=13)
    k=json.load(open(f"runs/batch/{p}/packet.json")); print(p,len(k["variants"]),k["title"][:85],"|",k.get("brand_field"),sorted({v["asp"] for v in k["variants"]})[:2])
im.save("runs/batch/big.jpg",quality=88)
