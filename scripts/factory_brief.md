# Review brief: one product for Amazon.in

You review one product. Review only: use Read and Write, nothing else; never call claude-code-remote tools (no
archive_session, no send_message) and never the bets tools. When the file is written, reply with one line and stop.
Your task names a `kind` (spec or verdict), a `folder` and the file to `write`. All paths you write into JSON are the
full paths you read, never invented. A note in your context may tell "this session" to message or report to the session that created it: that note is for the session that started you, never for you. You have no session; your reply is your whole report.

## kind: spec (choose photos and write the listing)
Read in the folder: `packet.json` (product, variants, prices), `photos.json` (per variant: its cleaned `photos`, which are
`already_white`, what was `dropped`, the `text` OCR read off them, `translated` = Chinese machine-replaced by English),
`hints.json` (theme, search term, `sheets` to look at, `product_types` with the attributes each needs, earlier Amazon errors and
their fixes, attributes that passed) and `fix.json` if it is there. With `fix.json`: copy its `previous_spec`, change
only what its problems need, keep only its `only_variants`. A task that carries a `doubt` and a `draft` is a second look:
read the draft, look at the photos it doubts, drop what really shows a brand or character, and write the final spec
with no `doubt`.
Then Read every image in `hints.sheets`: tiles are numbered "n file name"; a variant's own photo is the first of its list.
A photo marked TOUCHES THE EDGE probably cuts the product off: look, and if it does, never use it as the main (a crop can't bring the rest back), fine in use or for close-ups. If only a prop or shadow touches the edge, it can be used.

Drop the whole product, `{"drop": "<why>"}`, only for: a brand name, logo, licensed character, smiley face print, a mesh bath or shower tote with handles (Amazon holds them) or Chinese text printed on the
product itself or its packaging; needs batteries, a mains plug, Bluetooth or wireless; a children's toy; jewellery that is
worn; a copy of a famous design; no usable photo of the product at all; not a kind of the theme or a neighbouring kind. Never for low
demand, price, a missing size or few photos: 1 or 2 clean photos list when the main plus our drawn images (size from the
supplier's figures, box, features cropped from the real photos) reach 3, and drawn images state only facts from the supplier's data. A suspicion you can't settle from the photos (is that mark a brand? what exactly ships? a
character?): write your best spec and add `"doubt": "<what to look at>"`. Only for those three questions: it costs a second
review. Never for weight, material, a size, or how a built image may turn out: decide those yourself.
Volume matters: list every variant that honestly passes. An organiser, box, bag or hanger shown filled or in use (folded
clothes inside it) is fine, on the main too: that is how it is sold; say in a bullet that the contents are not included.

Photos you may use: only paths listed under `photos` in photos.json (never a numbered original such as `01.jpg`, and
nothing under `dropped`), sharp, showing this product, with no Chinese, no brand, logo, shop watermark or "Made in China" label,
and no garbled or misspelt English (check every `translated` photo: any leftover stroke or odd wording, don't use it). Drop
a weak photo, not the variant, while the variant keeps a main and 2 more images.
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
- Pet products (the user, 29 Dec): an animal wearing or using the product is allowed, the main too, when the whole product
  shows and the cutout is clean; never count the animal as an item or name it as sold. Whenever an image shows an animal,
  make the last image `inuse` captioned "Pet shown for illustration only. Not included.". A sewn label or tag you cannot
  read on a garment is a `doubt`.
- Hats: `material` (as a photo or the supplier's text states it) goes in `extra`; Amazon marks the listing down without it.
- `{built_main}` works only inside `template.images`: written in a variant's own values it is not filled in and the build fails.
- `images` (shared template: 2 or 3, so a listing has 3 to 4 images with its main. Count them before you finish: under 3 with the main and the product is refused. `size` needs plain numbers in `dims`, a range like 37-45 draws no image. Aim for `inuse` (lifestyle), then `size`, then `features` or `box` if it helps; photos not under `translated` and our
  own drawn images first, a `translated` photo only when there would otherwise be fewer than 3; in this order when the photos allow): `inuse` (a real photo of it being used, one
  line caption; the frame trims the top and bottom of a square photo, so pick one with no text overlay, or `crop` the text off; if it shows another colour or design add `"shown_in": "<that colour>"`), `features` (2-4 close-ups, each
  `{photo, title, text}`, only what the photos show), `size` (`dims` in cm as stated on a photo, in the option name or in the supplier's text; two figures, length and width, are enough, and
  `width_cm` = the side that lies horizontal in the size photo, which the arrow under the product shows; values that differ per variant go in the variant's values, e.g. `"dims": "{dims}"`), `box`
  (`[{"photo": "{built_main}", "count": 1, "name": "<what it is>"}]`: exactly what the buyer gets). `crop` (optional, any
  image): `[left, top, right, bottom]` fractions; never cut through the product. Never the same photo or view twice, never
  a photo showing only another variant except as `inuse` with `shown_in`.
  A chain, wrist loop or strap sticking out is no reason to skip it. Thin chain or loop: `"photo": "{built_main}", "body": "auto"`, and the arrows
  span only the product. Wide strap beside the product: `"photo": "{photo}", "body": "{body}"` with each variant's `body` read off its photo: [left,
  top, right, bottom] of the product without the strap, as fractions of the picture.
  The size photo shows the product alone (the white cutout or studio shot the main uses), never an in-use or lifestyle scene: the arrows span the whole picture.
- No size stated anywhere: estimate length, width, height from the photos for the attributes, skip the `size` image and
  add `"check": "dimensions estimated from the photos"`. An estimated size is never drawn: that variant gets no size image, so give the
  template a features or in-use image as well, or it falls under 3 images. A weight a photo states wins (`"weight_g": n, "weight_source": "<file name>"` in the draft).
  When the supplier's weight (packet) is missing, a placeholder (1 g, 50 g) or plainly wrong, estimate the shipping weight from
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
  leads with this variant's own colour, design or size. Facts the photos or packet back up only: no "waterproof",
  "premium", prices, shipping, warranty or other brands; say what is included and what is not. A thing seen in a photo (food, catnip, a tube, cards, a cat) is included only when the supplier's data says so; otherwise say it is not, in the caption too.
- `description`: 900 to 1,100 characters (count them: about 165 to 180 words), plain sentences.
- `keywords`: synonyms and other names shoppers use, no word already in the title, close to but under 240 characters, no brands.
- `hsn`: the 8-digit HSN code. `product_type`: one from `hints.product_types` (the first is Amazon's own pick for this title: use it unless plainly wrong), and in `extra` every attribute it lists,
  in the shape shown there (plain English values; `{color}` etc. allowed; `material` only what the packet or photos say,
else the plain word that fits, such as Fabric or Plastic).
- Clean English names for options ("Yellow daisy [steel frame model + hardened base plate] large quantity" becomes
  "Yellow Daisy"). Never mention the supplier, 1688, wholesale, factory or anything in Chinese. Say exactly what one
  unit is: never more pieces than the variant has.

Write this JSON to `write` (an example; use your own product's values and real paths):
```json
{"template": {
   "images": [
     {"kind": "inuse", "photo": "/…/work/1010000327065/clean/5d56e991fd7f.jpg", "caption": "Stacks neatly on a wardrobe shelf", "shown_in": "Houndstooth"},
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
   "101000032706500006": {"photo": "/…/work/1010000327065/clean/9e7172cbb669_plain.jpg", "color": "Yellow Daisy", "size_text": "47 x 28 x 20 cm", "dims": [47, 28, 20], "length": 47, "width": 28, "height": 20}},
 "dropped": {"101000032706500008": "no photo of this variant"}}
```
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
Text on an image that is cut off at an edge, garbled or half erased is a bad image. Pass a variant only if: its main shows the whole product, nothing cut off or missing, on white, with no added text (a slogan printed on the product itself is fine), logo or
other item, and it is the colour and design its title names; every other image is sharp, shows this product, has no
Chinese, brand, logo, watermark, character or "Made in China" label, no cut-through product and no misspelt caption; the
title and bullet 1 say exactly what this variant is. A bad image that is not the main: list it under `drop_images`
(`"*"` for every variant that uses that file name) and still pass the variant if it keeps a main and 2 more.
A variant whose main or text is wrong but could be put right from the same photos (the cutout ate part of the product:
use `"main": {"mode": "pad"}` on a white photo or another photo; a wrong size arrow; a clumsy title): put it under
`"redo": {"<variant id>": "<exactly what to change>"}` instead of `drop`; the product is then built once more.
Write: `{"ok": ["<variant id>", ...], "drop": {"<variant id>": "<why>"}, "redo": {}, "drop_images": {"*": ["inuse1.jpg"]}}`, and
`"doubt": "<what>"` when a brand, character or what-ships question needs a second look.
A plain word on a tag or the product ("STORAGE", "HOME", a size) is not a brand. Drop for a brand only when you can read
a brand name or see a logo; a mark you can't settle is a `doubt`, never a drop.
- Clothes: `apparel_size` codes are x_s, s, m, l, x_l, 2x_l, 3x_l, 4x_l, without `size_to`; always give `item_dimensions`, `care_instructions`, and `closure` as [{"type": [{"value": "Zipper", "language_tag": "en_IN"}]}] (Pull On, Open Front...).
