# Writes a dog bandana set's spec without a reviewer (0 tokens a product instead of about 40,000). Look at the photos and the size chart first, then:
# bandana(product id, name, material, (base cm, side cm, neck cm or None), {variant suffix: (colour, the print in words, a use sentence)}, grams, weight source, search terms)
import json
from pathlib import Path

def bandana(q,name,mat,size,designs,g,src,words):
    b,sd,n=size; L=lambda x:[{"value":x,"language_tag":"en_IN"}]; cm=lambda x:{"value":x,"unit":"centimeters"}
    ph={x["id"]:x for x in json.load(open(f"runs/batch/{q}/photos.json"))}
    T={"photo_notes":"Each main is the variant's own photo, already on white. Close-ups are cropped from it.","notes":f"Written by hand from the supplier's size chart ({b} x {sd} x {sd} cm{f', neck up to {n} cm' if n else ''}). No option names: each design is named from its own photo.",
     "check":"no option name from the supplier: named from its photo",
     "images":[{"kind":"features","items":[{"photo":"{photo}","crop":[.25,.38,.75,.78],"title":"Print Close-up","text":"{d2}"},{"photo":"{photo}","crop":[.12,0,.88,.38],"title":"Tie-On Ends","text":"The two long ends knot behind the neck, with no buckle or clip."}]},
      {"kind":"box","items":[{"photo":"{built_main}","count":1,"name":"Dog bandana"}]}],
     "draft":{"brand":"BLUETAILS","title":f"BLUETAILS {name} | Triangle Tie-On Scarf | {b} x {sd} cm{f', Neck up to {n} cm' if n else ''} | {{color}}",
      "bullets":["{color}: {d1}",f"Size: the triangle is about {b} cm across the top and {sd} cm along each side{f', for dog necks up to about {n} cm' if n else ', so measure the neck and leave length for the knot'}",
       "Easy to Tie: lay the point on the chest and knot the two long ends behind the neck, with no buckle or clip",f"{mat} Cloth: a light woven {mat.lower()} scarf that folds flat into a pocket or a walking bag","What Is Included: one bandana in the design shown; the collar and leash are not included"],
      "description":f"This triangle bandana dresses up a dog for a walk, a visit or a photo. The design is {{color}}: {{d1}}. It is cut from light woven {mat.lower()} and measures about {b} cm across the top and {sd} cm along each side{f', which fits dog necks up to about {n} cm' if n else ''}. Measure round your dog's neck with a soft tape first, and leave some length for the knot. To put it on, lay the triangle on the chest with the point facing down, bring the two long ends round the neck and tie them behind. There is no buckle, clip or strap to fasten, and it can sit over a collar your dog already wears. For a smaller neck, roll the top edge over once or twice before tying, so the point sits higher on the chest. The cloth folds flat, so it is easy to keep in a pocket or a walking bag. {{wear}} You receive one bandana in the design shown. The collar, leash and any other accessories are not included.",
      "keywords":words,"hsn":"63079090","product_type":"PET_APPAREL","weight_g":g,"weight_source":src,"batch":"26",
      "extra":{"color":L("{color}"),"size":L(f"{b} x {sd} cm"),"material":L(mat),"fabric_type":L(mat),"breed_recommendation":L("Dog"),"specific_uses_for_product":L("Active"),"style":L("Classic"),"item_dimensions":[{"length":cm(b),"width":cm(sd),"height":cm(.1)}],"model_name":L("Not Applicable"),"pet_apparel_type":[{"type":"bandana"}]}}}
    V={}
    for i,(c,d,u) in designs.items():
        k=next(x for x in ph if x[-3:]==i); V[k]={"photo":ph[k]["photos"][0],"color":c,"main":{"mode":"pad"},"d1":d,"d2":d[0].upper()+d[1:]+".","wear":u}
    x=T["draft"]["description"].format(**next(iter(V.values()))); print(q,len(x),[len(z.format(**next(iter(V.values())))) for z in T["draft"]["bullets"]],len(T["draft"]["title"])+20)
    Path(f"runs/batch/{q}/mine.json").write_text(json.dumps({"template":T,"variants":V,"dropped":{k:"same design as another listing of ours" for k in ph if k not in V}, "revive": list(V)}, ensure_ascii=False))
