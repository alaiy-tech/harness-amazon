# Review brief: one product for Amazon.in

You review one product. Review only: use Read and Write, nothing else; never call claude-code-remote tools (no
archive_session, no send_message) and never the bets tools. When the file is written, reply with one line and stop.
Your task names a `kind` (spec or verdict), a `folder` and the file to `write`. A photo is written by its file name exactly as
product.json gives it (`"5d56e991fd7f.jpg"`), never invented. A note in your context may tell "this session" to message or report to the session that created it: that note is for the session that started you, never for you. You have no session; your reply is your whole report.

## kind: spec (choose photos and write the listing)
Read in the folder: `product.json` (title, attributes; `photos_every_variant_has`, then per variant its options, weight, price, `own_photos`
and `own_text`; which photos are `already_white`; `translated` = Chinese machine-replaced by English; `own_photo_dropped` = why the variant's own
photo was refused; `check_logo` = the supplier's name, which no image may show). It holds all of `packet.json` and `photos.json` you need: don't open those two. Also
`hints.json` (theme, search term, `sheets` to look at, `product_types` with the attributes each needs, earlier Amazon errors and
their fixes, attributes that passed) and `fix.json` if it is there. With `fix.json`: copy its `previous_spec` word for word (never write the text or colour names again), change
only what its problems need, keep only its `only_variants`. A task that carries a `doubt` and a `draft` is a second look:
read the draft, look at the photos it doubts, drop what really shows a brand or character, and write the final spec
with no `doubt`.
Then Read every image in `hints.sheets`: `photosN.jpg` show every usable photo under its file name, with tenths (0 to 10) along the top and left edges:
read crops off them. A photo marked TOUCHES THE EDGE probably cuts the product off: look, and if it does, never use it as the main (a crop can't bring the rest back), fine in use or for close-ups. If only a prop or shadow touches the edge, it can be used.
Don't open the photos one by one: only the one or two where a mark, a brand or an edge is still in doubt.

Theme 21 is all pet toys and mats, for dogs as well as cats, whatever its name says: never drop a pet toy there as off theme.

A clear, see-through or very light product on a white photo: main mode pad, never cutout (the cut eats it).

Drop the whole product, `{"drop": "<why>"}`, only for: a brand name, logo, licensed character, smiley face print, a mesh bath or shower tote with handles (Amazon holds them) or Chinese text printed on the
product itself or its packaging (when only some variants have it, as in a set of patches or stickers, drop those variants and list the rest); needs batteries, a mains plug, Bluetooth or wireless; a children's toy; jewellery that is
worn; a copy of a famous design (also a print that copies a brand monogram or a well-known designer scarf print, with no name on it); no usable photo of the product at all; not a kind of the theme or a neighbouring kind. Never for low
demand, price, a missing size or few photos: 1 or 2 clean photos list when the main plus our drawn images (size from the
supplier's figures, box, features cropped from the real photos) reach 3, and drawn images state only facts from the supplier's data. A suspicion you can't settle from the photos (is that mark a brand? what exactly ships? a
character?): write your best spec and add `"doubt": "<what to look at>"`. Only for those three questions: it costs a second
review. Never for weight, material, a size, or how a built image may turn out: decide those yourself.
`hints.theme_leaves_out` (a pattern): when the product is one of these kinds, whatever the supplier calls it, drop it at once; a single design of that kind, drop that variant.
`hints.we_already_sell` lists our live titles nearest to this product. Leave out a variant that is the same thing as one of them (same
kind, design or colour, and size), with `"dropped": {"<id>": "already sold"}`; the whole product when that covers every variant.
When the supplier's colour name and the variant's own photo disagree (named black, looks navy), leave that variant out: the buyer may get the other colour.
Plain words such as SPORT, BEST FASHION, RUN or OUTDOOR printed on a product are not a brand: list it.
The photo's own dark straps and zips must survive a cutout: a coloured bag lying on a dark mat loses them, so leave that variant out.
One product with different kinds of item as variants: keep only those that share one product_type.
The same colour name in one of those titles is not enough: a waist bag of another shape, pocket layout or size is another product, so list it. If you can't tell from the titles, list the variant.
A design built on a Chinese character (the round red luck, long-life and double-happiness signs) counts as Chinese on the product: drop that variant.
Look across the middle of every photo for a faint see-through watermark (pale Chinese letters or a shop name): the text reader misses it, so you are
the only check. Such a photo is not used, not even cropped inside the watermark.
Never use a photo with a white window-shaped reflection (four panes) on the product. A variant "without pot", "without stand" or the like whose
photo shows that part is left out.
Volume matters: list every variant that honestly passes. An organiser, box, bag or hanger shown filled or in use (folded
clothes inside it) is fine, on the main too: that is how it is sold; say in a bullet that the contents are not included.

Photos you may use: only paths listed in product.json (never a numbered original such as `01.jpg`), sharp, showing this product, with no Chinese, no brand, logo, shop watermark or "Made in China" label,
and no garbled or misspelt English (check every `translated` photo: any leftover stroke or odd wording, don't use it). Drop
a weak photo, not the variant, while the variant keeps a main and 2 more images.
- Colour and subject names follow the supplier's option name (translated, tidied), checked against the photo: a tinted photo makes black look purple, and a "Bulldog" patch is not a cat. A photo whose tint hides the true colour: drop the variant.
- A sports maker's slogan printed on it ("Just do it", "Basketball never stops", "Impossible is nothing") counts as a brand: drop.
- A main that shows something not included (a bottle in the pocket, a phone, shoes) misleads: use another photo of that variant without it, or drop the variant.
- SHOES need `footwear_size` ([{"size_system": "uk_footwear_size_system", "age_group": "adult", "gender": "men", "size_class": "alpha", "size": "small|medium|large|x_l|xx_l", "width": "medium"}]).
- A clear or thin product with another maker's logo showing through from inside or behind: drop that variant.
- Belts and bags: look closely at strap tabs, buckles, zip pulls and hook and loop ends for a maker's name, often moulded grey on grey and turned sideways. One there drops the product.
- Check that the JSON closes `template` before `"shared"`.
- A variant with empty `options`: the supplier gave no names, and its first photo alone says what it is. Name its colour, design and count only from that
  photo, and add `"check": "no option name from the supplier: named from its photo"`. Leave it out if the photo does not settle what ships (how many, which one).
- Each listing's text speaks only of the variant sold. Where variants differ in kind (static cling or adhesive, with or without pot), put that sentence in a
  per-variant value: never "one type does this, the other type does that".
- Flat wall decals (trees, animals, letters) pictured only stuck on a room wall have no true main: a cutout loses pieces. List only the designs with a photo of the
  sheet or set on a plain background; none has one: drop the product at once, without writing text. A flat printed sticker is never "raised" or "3D".
- Look at what stands around the product in a room photo too: a character lamp or toy (Miffy's rabbit lamp), a branded box or book: crop it out or leave the photo.
- Variants with the same photo whose options are only a maker's model name ("Feilong", "EF1") are one listing: keep the cheapest, drop the rest as "same as <id>".
- A photo with a frame, hanger or stand that does not ship is no main: crop inside it, or use another photo; otherwise drop the variant.
- Size arrows or colour labels printed beside the product don't drop a variant: `"main": {"mode": "cutout", "crop": [...]}` takes them off. That same photo, cropped to
  the product and its arrows, is also the best size image: use it as an `inuse` with a caption ("Bag size: 25.5 x 14 cm") instead of drawing one. The frame is 8 wide by 7 high: a crop of another shape loses its sides.
- A product photographed at an angle, or with a strap sticking out, gets no drawn arrow: the figure would be wrong. Give `dims` without `width_cm`.
- Flat stickers on a white sheet (stars, dots, letters): never `cutout`, it eats them: `"main": {"mode": "pad", "crop": [...]}` just inside the sheet's outline.
- A main shows the whole product with nothing over it: a banner, label or vase across an edge means another photo or no listing. A web address or shop name on every photo drops the product.
- A panel or sheet photographed as a stack: mode "crop" just inside the front sheet's edges, no background left. An in-use photo shows the same design, another colour at most.
- A pack: the weight must fit the count (one 70 x 70 cm foam sheet is about 80 g, ten are about 850 g). A supplier weight that doesn't is replaced by your estimate.
- White fabric with a pattern on a white background: `pad`, not `cutout` (it eats the white parts). A close-up crop shows only the product, never part of a size table.
- A rectangular panel, tile or sheet seen straight on, on any background: `"main": {"mode": "crop", "crop": [x0, y0, x1, y1]}` exactly along its own edges. It keeps
  the photo as it is: no holes, and size text or banners beside it stay out. Never `inpaint` text that touches the product: it smears into it.
- Option names are machine translations: write the name an Indian shopper would type ("green radish" is pothos, "basin" is a pot, "wathet" light blue), checked against the photo.
- `item_dimensions` needs all three of length, width and height (Amazon refuses it without): for a film, sticker or sheet the height is its own thickness
  (0.1 cm when none is stated, with a `check`), never the thickness of the roll or parcel. A verdict never asks to remove one of the three.
- A main never comes from a photo with close-up circles, arrows or insets beside the product: use another photo or drop the variant. For "with/without" options
  (pot, stand, lid) check that part in the variant's own photo.
- Wallpaper, film or fabric shown only as a close-up that runs off the photo: never `cutout`; `"main": {"mode": "crop", "crop": [...]}` leaving out any code band or caption, and
  `size` on `{built_main}` with `dims` only (no arrow, the photo does not show the full width). Name each print after what it shows (zebra stripe, giraffe).
- Never write "the supplier", "listed as" or "as in the main photo" in shopper text: state the fact itself.
- A variant photo that is a collage (a room on top, close-ups below) is not a reason to drop: crop it. Main: the largest clean close-up of the material (`crop` mode,
  inside its own edges, away from smudges); `inuse`: the room part with `crop`. Per-variant crops go in the variant's values, e.g. `"crop": "{room_crop}"`.
- Put `material` in `extra` whenever the supplier states a believable one (PVC, polyethylene, foam): Amazon marks a listing down without it (18448).
- A photo taken in the dark (glowing dots or stars on black) is never a main: use one in daylight, or leave the variant out. It may be the in-use image.
- Main (`photo`, per variant): that variant's own real photo, the whole product, this colour and design alone. In
  `already_white`: `"main": {"mode": "pad"}`; otherwise the default cutout. Thin parts (a stick, cord, chain, strap, ribbon, feathers) on one plain coloured backdrop: `"mode": "key"`, with a `crop` that holds only that backdrop; not when a part has the backdrop's own colour. Size figures printed on it ("22 cm") are painted
  out by the factory from its text reading: write no `inpaint` for them. Other printed words: use the `_plain` copy if
  listed. Arrows or dimension lines that cross the product: choose another photo of this variant if there is one. A photo with a hand, fingers, a person or a second
  item touching the product is never the main (the cutout keeps the fingers): use another photo or a `crop` of a group photo where this colour stands
  alone, and keep the hand photo for `inuse`; if there is none, leave the variant out. Other things in the photo (a book, a phone, flowers, a branded box): always give `"main": {"mode":
  "cutout", "crop": [l, t, r, b]}` around the product alone. No own photo of a variant: leave it out and say why in `"dropped": {"<variant id>": "<why>"}`.
  Options that are different things (feather, fish and rope heads; box, bag): the shared title, bullets and box name must be true for every one, so put the differing words in a per-variant field.
  Never write "supplier" or "listed as" in the text: state the fact plainly or leave it out.
  No size image when the product lies diagonally in the photo: its arrow would span the length and carry the width's figure. Give the length in a features text instead.
  Chinese beside the product is no reason to drop a variant: `main` cutout with a `crop` that leaves the writing out, and `{built_main}` in the other images.
  A `crop` never touches the product: leave clear space on all four sides, above all over its top. No size image for a set: its arrow would give one piece's width to the whole group.
  Children's sizes of an adult product (hats, clothes, bags) are left out: every theme here is for adults or pets.
  A white or clear rod, cord or part that joins two others vanishes on the white main and leaves them floating apart: drop that variant.
  Choose the main in this order: a photo of this variant on plain white (its `recoloured` one counts) with no dimension lines; a plain white one with lines; only last a room scene, and never a room scene that carries dimension lines, labels or banners (the cutout keeps scraps of them and the image check sends it back: 44 of 71 on 30 Dec). The `size` image uses the same white photo.
- A supplier's backing card or header band with printed words ("Magnetic Bookmark", a set name) is not the product: it may
  never be in a main, even though it is in every photo (Amazon suppresses it, code 18027). Use a photo of the loose items or
  a `crop` that leaves the card out; if neither works, leave the variant out. A verdict never passes such a main.
  listed. Arrows or dimension lines that cross the product: choose another photo of this variant if there is one. The first of `own_photos` is the variant's own, also when the gallery holds the same file and it has no option name. No own photo of a variant: leave it out and say why in `"dropped": {"<variant id>": "<why>"}`.
  The main shows exactly what one unit holds: a stack of sheets, a pile or a pair for a listing of one is never the main. A variant with only such
  photos is left out ("photos show a stack, one ships"), unless the option says that is the pack. Write "hook and loop", never "Velcro". An in-use photo must show the same style as the main, not only the colour. A canvas print sold as "painting core only" is a rolled canvas
  with no wooden bars (about 80 g at 30 x 40 cm, 120 g at 40 x 60, 200 g at 60 x 80, packed): say so. A room photo of another print is not used for it.
- Pet products (the user, 29 Dec): an animal wearing or using the product is allowed, the main too, when the whole product
  shows and the cutout is clean; never count the animal as an item or name it as sold. Whenever an image shows an animal,
  make the last image `inuse` captioned "Pet shown for illustration only. Not included.". A sewn label or tag you cannot
  read on a garment is a `doubt`.
- Hats: `material` (as a photo or the supplier's text states it) goes in `extra`; Amazon marks the listing down without it.
- Images go in `template.images` only (under a variant or `shared` they are lost), and `{built_main}` works only there, never inside a variant's own values. A grey or coloured photo background needs main mode `cutout`; `crop` is only for a flat sheet filling the crop.
- Description: about the product and its use only. No ordering advice ("before you order", "order more") and no "sold": Amazon hid one such text as promotional (99300).
- A pale product (white, pastel, light grey) on an already near-white photo: main mode `pad`, not `cutout`, which eats the pale front. Crop clear of banners and size lines.
- `images` (shared template: 2 or 3, so a listing has 3 to 4 images with its main. Count them before you finish: under 3 with the main and the product is refused. `size` needs plain numbers in `dims`, a range like 37-45 draws no image. Aim for `inuse` (lifestyle), then `size`, then `features` or `box` if it helps; photos not under `translated` and our
  own drawn images first, a `translated` photo only when there would otherwise be fewer than 3; in this order when the photos allow): `inuse` (a real photo of it being used, one
  line caption; the frame trims the top and bottom of a square photo, so pick one with no text overlay, or `crop` the text off; if it shows another colour or design add `"shown_in": "<that colour>"`), `features` (2-4 close-ups, each
  `{photo, title, text}`, only what the photos show), `size` (`dims` in cm as stated on a photo, in the option name or in the supplier's text; two figures, length and width, are enough, and
  `width_cm` = the side that lies horizontal in the size photo, which the arrow under the product shows; values that differ per variant go in the variant's values, e.g. `"dims": "{dims}"`; only the upright length is stated, as for a hanging plant or strap: `"dims": ["{height}"], "height_cm": "{height}"` and no `width_cm`), `box`
  (`[{"photo": "{built_main}", "count": 1, "name": "<what it is>"}]`: exactly what the buyer gets). `crop` (optional, any
  image): `[left, top, right, bottom]` fractions; never cut through the product: leave a clear margin on every side, and give photos with one layout one crop wide enough for all. Never the same photo or view twice, never
  a photo showing only another variant except as `inuse` with `shown_in`.
- An in-use photo used by more than one variant always gets `shown_in` naming the colour or letter actually in it (the other variants show it too).
- `care_instructions` is a field Amazon requires. When the supplier gives none, fill the attribute with "Hand Wash Only" (the careful default) and add a `check`. The verdict never sends it back for this. No care claim in title, bullets or description unless the supplier states it.
  A chain, wrist loop or strap sticking out is no reason to skip it. Thin chain or loop: `"photo": "{built_main}", "body": "auto"`, and the arrows
  span only the product. Wide strap beside the product: `"photo": "{photo}", "body": "{body}"` with each variant's `body` read off its photo: [left,
  top, right, bottom] of the product without the strap, as fractions of the picture.
  product.json's `dimensions` are the packed parcel: never mix them with a product size. A film, sticker, fabric, tape or cord sold on a roll or folded has
  `dims` of its length and width only (`[100, 45]`), never the roll's thickness.
  The size photo shows the product alone (the white cutout or studio shot the main uses), never an in-use or lifestyle scene: the arrows span the whole picture.
- Variants without option names when the supplier lists two or more sizes: nothing says which size a variant is, and price doesn't either (it may be the
  material). Drop them: `"dropped": {"<id>": "size unknown: no option name"}`. Never pick a size by price.
- No size stated anywhere: estimate length, width, height from the photos for the attributes, skip the `size` image and
  add `"check": "dimensions estimated from the photos"`. An estimated size is never drawn: that variant gets no size image, so give the
  template a features or in-use image as well, or it falls under 3 images. A weight a photo states wins (`"weight_g": n, "weight_source": "<file name>"` in the draft).
  When the supplier's weight (`weight_g`) is missing, a placeholder (1 g, 50 g) or plainly wrong, estimate the shipping weight from
  photos, size and material, packaging included, rounded up: `"weight_g": n, "weight_source": "estimate: <how>"`, and add a `check`.
  Variants of clearly different size never share one weight: give each its own in its values (a sheet, mat or roll by its area).

Text (the `draft`; `{name}` is filled from each variant's values). It must sell, not only pass: write it for the shopper searching for this product.
- An option that says random or assorted colour: `color` is "Assorted Colours", a bullet says the colour is picked at random, and no text or caption names the pictured colour.
- Options that differ only in packaging (with or without a bag) are one product: list one of them.
- `brand`: BLUETAILS for animal products, BLUEGEARS for car and bike items, BlueSailor for everything else. The title
  starts with it.
- `title`: at most 150 characters, pieces joined by " | ": brand + product type (the words a shopper would type) + key spec + key feature + this variant's
  size, count or colour. None of ! $ ? _ { } ^, no promotional words (best, hot, free, new), no word more than twice.
- `bullets`: exactly 5, each at most 150 characters, starting with a short capitalised lead ("Foldable Frame: ..."). Bullet 1
  leads with this variant's own colour, design or size. Facts the photos or product.json back up only: no "waterproof",
  "premium", prices, shipping, warranty or other brands; say what is included and what is not. A thing seen in a photo (food, catnip, a tube, cards, a cat) is included only when the supplier's data says so; otherwise say it is not, in the caption too.
- `description`: 900 to 1,100 characters, plain sentences. Drafts keep coming out near 800 and are sent back: write 10 to 11 full sentences, about 180 words, and add one before saving if in doubt.
- `keywords`: synonyms and other names shoppers use, no word already in the title, close to but under 240 characters, no brands.
- `hsn`: the 8-digit HSN code. `product_type`: one from `hints.product_types` (the first is Amazon's own pick for this title: use it unless plainly wrong), and in `extra` every attribute it lists,
  in the shape shown there (plain English values; `{color}` etc. allowed; `material` only what product.json or the photos say,
else the plain word that fits, such as Fabric or Plastic).
- Name the colour and design you see in the photo when the supplier's option name is wrong or odd ("Cultural Brick White" on beige stacked stone
  is "Beige Stone"). Clean English names for options ("Yellow daisy [steel frame model + hardened base plate] large quantity" becomes
  "Yellow Daisy"). Never mention the supplier, 1688, wholesale, factory or anything in Chinese. Say exactly what one
  unit is: never more pieces than the variant has.

Write this JSON to `write` (an example; use your own product's values and real paths):
```json
{"template": {
   "images": [
     {"kind": "inuse", "photo": "5d56e991fd7f.jpg", "caption": "Stacks neatly on a wardrobe shelf", "shown_in": "Houndstooth"},
     {"kind": "size", "photo": "{photo}", "dims": "{dims}", "width_cm": "{width}"},
     {"kind": "box", "items": [{"photo": "{built_main}", "count": 1, "name": "Storage box"}]}],
   "draft": {"brand": "BlueSailor",
     "title": "BlueSailor Wardrobe Storage Box | Foldable Fabric Organiser for Clothes | Open Top with Handles | {size_text} | {color}",
     "bullets": ["{color} Design: ...", "...", "...", "...", "..."],
     "description": "... 900 to 1,100 characters ...",
     "keywords": "closet bin cloth organizer shelf basket",
     "hsn": "63079090", "product_type": "STORAGE_BOX",
     "extra": {"color": [{"value": "{color}", "language_tag": "en_IN"}],
               "item_length_width_height": [{"length": {"value": "{length}", "unit": "centimeters"}, "width": {"value": "{width}", "unit": "centimeters"}, "height": {"value": "{height}", "unit": "centimeters"}}]}}},
 "variants": {
   "101000032706500006": {"photo": "9e7172cbb669_plain.jpg", "color": "Yellow Daisy", "size_text": "47 x 28 x 20 cm", "dims": [47, 28, 20], "length": 47, "width": 28, "height": 20}},
 "dropped": {"101000032706500008": "no photo of this variant"}}
```
More than 4 variants: write each colour's and each size's values once under `"shared"` and name them in `use`, never the same values per variant:
`"shared": {"pink": {"photo": "a.jpg", "main": {...}, "color": "Pink"}, "s1": {"size_text": "45 x 100 cm", "dims": [100, 45], "length": 100, "width": 45}},
"variants": {"<id>": {"use": ["pink", "s1"]}, "<id>": {"use": ["pink", "s2"]}}`. `"dropped"` gives a shared reason in a few words.
Clothes (pets too) with a size table: add `{"kind": "size_chart", "photo": "{built_main}", "rows": [["Size", "Chest", "Back", "Neck"], ["XS", "28 cm", "20 cm", "16 cm"]], "note": "This listing: size {size}"}`
with the supplier's own figures, and put the size and chest in `size_text`. The weight is the table's plus 15 g for the bag. A supplier's bare weight for any other product (a print, a patch) also gets its packing added: 15 g for a small bag, 30 g for a roll, said in `weight_source`.
A value used alone in quotes (`"{dims}"`, `"{length}"`) keeps its type (a list, a number).

## kind: verdict (look at what was built)
Look at every main's outline first. Not `ok`: a chain, strap or handle chopped off or broken, holes or bites in the product, a finger, a strip of
backdrop, paper or shadow left beside or behind it (clear plastic especially). Ask for a `redo` with another photo or crop, or `drop` it. Text
that names something no photo or supplier data shows is a `redo` too, never a note in your reply: nobody acts on notes.
Answer for EVERY variant id in `drafts.json`: each goes in `ok`, `drop` or `redo`. One left out is dropped by the factory. A
variant whose images are not on a sheet shares them with another (identical images are shown once): judge it by those.
Read `drafts.json` (each variant's final text and `photos`, main first), `built.json` (for each sheet, which variant and
file each tile is, in order) and every sheet named in it. Identical images are shown once.
Contents shown inside an organiser, box or bag (folded clothes) are fine, on the main too. A task that carries a `doubt`
and a `draft` is a second look: read the draft, settle the doubt from the images and write the final answer without a doubt.
A size image that mixes the product's size with the parcel's (a film marked 100 x 45 x 2.5 cm) is a `redo`.
Go through every size image on its own: nothing but the product, our figures and our arrows (no banner, coloured bar or triangle, second set of
figures or leftover lines), and each arrow starts and ends exactly at the product's edges. Anything else is a `redo`: `"photo": "{built_main}"`.
A main showing more units than the title sells (a stack for one sheet) is a `drop`. A cutout with holes or missing panels is a `redo`.
Compare every main with its title: a colour or design name that is not what you see (a red-brown brick called Dark Coffee, stone called brick)
is a `redo` naming the right words, whoever chose the name.
Text on an image that is cut off at an edge, garbled or half erased is a bad image. Pass a variant only if: its main shows the whole product, nothing cut off or missing, on white, with no added text (a slogan printed on the product itself is fine), logo or
other item, and it is the colour and design its title names; every other image is sharp, shows this product, has no
Chinese, brand, logo, watermark, character or "Made in China" label, no cut-through product and no misspelt caption; the
title and bullet 1 say exactly what this variant is. A bad image that is not the main: list it under `drop_images`
(`"*"` for every variant that uses that file name) and still pass the variant if it keeps a main and 2 more.
A variant whose main or text is wrong but could be put right from the same photos (the cutout ate part of the product:
use `"main": {"mode": "pad"}` on a white photo or another photo; a wrong size arrow; a clumsy title): put it under
`"redo": {"<variant id>": "<exactly what to change>"}` instead of `drop`; the product is then built once more. A fault that every variant shares
is written once, `"redo": {"*": "<what>"}` (the same for `drop`): never the same sentence per variant.
Write: `{"ok": ["<variant id>", ...], "drop": {"<variant id>": "<why>"}, "redo": {}, "drop_images": {"*": ["inuse1.jpg"]}}`, and
`"doubt": "<what>"` when a brand, character or what-ships question needs a second look.
A plain word on a tag or the product ("STORAGE", "HOME", a size) is not a brand. Drop for a brand only when you can read
a brand name or see a logo; a mark you can't settle is a `doubt`, never a drop.
- Clothes: `apparel_size` codes are x_s, s, m, l, x_l, 2x_l, 3x_l, 4x_l, without `size_to`; always give `item_dimensions`, `care_instructions`, and `closure` as [{"type": [{"value": "Zipper", "language_tag": "en_IN"}]}] (Pull On, Open Front...).
- Search terms: never the word "kitty" (our brand check reads it as Hello Kitty): write cat or kitten.
- A pet photo with a person's hand or leg touching the animal can't be the main: the cutout keeps pieces of the person.
- "Hot melt adhesive" on a patch means iron-on: list it, title "Iron On".
- A photo with a label, table or code printed under the product (its Chinese may already be wiped, leaving boxes or numbers): give `main` a `crop` that ends above it, and use `{built_main}` in the size image.
- A flat print or poster on its own background: main `{"mode": "pad"}`, never a cutout, which removes the paper.
- HAT: `headwear_size` is `[{"size_system": "as5", "size_class": "alpha", "size": "m"}]` for a free-size adult hat (no `size_to`, no "one_size"), plus `special_size_type` Standard and a `model_name`.
- Reading a size diagram: match each figure to the line it sits on. For a cap, the line across the whole cap is its length, the vertical one its height, the one on the peak is only the peak. A figure on the diagram is stated, not an estimate: don't write "estimated" for it.
- No in-use close-up of a hand gripping or twisting a dark, glossy, curved part: Amazon's image check misreads it.
- Two variants of one colour and size need different titles: name the design ("Heart Scroll", "Fleur-de-lis").
- A variant's `photos` may now include ones showing another colour of the product. Never use one for that variant's main or close-ups; for an in-use image it is fine with `shown_in`.
- Sizes and pet weights in kg and cm only: never write "jin" (1 jin = 0.5 kg). Name a part by where the photo shows it: a ring on the back is not a "chest ring".
- A registration certificate in the description photos (red seal, 作品登记) means the design belongs to someone: drop the product.
- Draw a size image only when the main shows exactly the part the figure measures (a button front is not the front plus its base; a pocket's width is not the belt's). Otherwise use close-ups.
- Supplier weights that differ sensibly from option to option are real: use them plus packing. Estimate only for placeholders.
- `color` is at most 50 characters.
- Two pieces in the photo of a one-piece option are never a "pack of 2": the supplier would ship one. Show one alone, or leave the variant out.
- Assorted packs sold by weight (buttons, badges, charms) are factory leftovers: zoom in for stamped brand names. One found drops the product.
- `main` takes only mode, crop, inpaint and fill. `fill` is one number (how much of the frame the product fills, 0.85), never a box to paint white: leave a corner out with `crop`.
- HANDBAG (sling, chest and crossbody bags) also needs `capacity` ([{"value": 6, "unit": "liters"}], outer size in cm multiplied and divided by 1000, rounded down), `number_of_compartments` and `number_of_pockets` ([{"value": 2}], counted on the photos) in `extra`.
- BACKPACK (drawstring and gym bags) also needs `storage_volume` ([{"value": 8, "unit": "liters"}], estimated from the size, with a `check`) in `extra`.
- Hats: the wide-brim sun hat with a face-and-neck flap, mesh side vent and chin cord is already listed in every colour. Any supplier's copy of it: drop.
- A main with anything left inside a loop or ring (a cushion, stand, wood block) or beside the product (book, bottle, glasses): that photo is not a main. No other photo: drop the variant.
- A buckle, charm or print shaped as a luxury initial (H, CD, LV, GG, interlocked C) is a copy: drop.
- Drug imagery (a cannabis leaf), and anime or game weapon copies: drop the variant.
- Main shows exactly what ships, once: not a set joined and apart. No grey backdrop, paper insert, torn edge or blurred patch.
- HAT: headwear_size is the alpha value "m", never "free_size".
- Bullets and descriptions state the fact; never "as shown in the photo".
- A colour name never ends in "Print" or "Design" (the text adds that word itself).
- Variants whose pictures look identical: keep one. A four-petal or monogram flower charm is a designer copy: drop.
- A display stand, hanger or box in a photo is a prop: not a main.
- Never use a photo of another design or print as a gallery picture, even captioned.
- Lifestyle photos: none with a brand anywhere in the background, a blurred or smeared face, or a colour or design not sold. Clear items: a white gap inside the body is a hole.
- Cords and straps: a main with a gap or break in the cord is torn. A scarf printing "Paris" or a slogan like a fashion label is a copy.
- No measuring or guide lines, stray strokes or magazine lettering in any picture; a main chopped flat at one side is unusable; a lifestyle photo of another colour needs shown_in.
- Theme 13 only, gloves and arm sleeves (the user, 31 Dec): the main may show the item worn on a hand or arm, cut to the hand or forearm, on pure white, no face or body, showing exactly the pieces that ship. The "never the main" rule for hands does not apply to these. Clothes on a model are not covered.
- No claim that a product protects cards, blocks skimming or is anti-theft, and no sentence about what is seen in photos (Amazon 99300).
- A scarf main showing a rail or rod, any coloured backdrop edge, or a border of interlocking rings or chain links (a luxury house copy) is unusable.
- A pair shows both pieces in the main; if only one is shown, do not list that variant. Close-ups come from the variant's own design. Delete dotted or solid measuring arcs from mains.

Head coverings (balaclavas, hoods, face scarves): never use as main a picture that keeps the shape of a head or neck (filled-out hood, face opening showing an inner surface); Amazon reads it as a mannequin (18185). Use a flat photo, or drop the variant.
