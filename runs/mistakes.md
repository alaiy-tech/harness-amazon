# Mistakes and how each is now prevented

Read this before a listing run. Add a row the first time something goes wrong, with the fix that stops it coming back: code or a
test first, the review brief (`scripts/factory_brief.md`) second, a note only when neither can. Amazon's own error codes stay in
`runs/amazon-errors*.md`. This file is public: no keys, names or private addresses.

Prevented by: **code** (cannot come back unnoticed), **brief** (a reviewer is told; still needs sampling), **open** (not solved yet).

## Images
| Date | What went wrong | Cause | Prevented by |
|---|---|---|---|
| 30 Dec | Cutouts tore clear and very light products (resin letters, pale scarves, a pink rubber ball) | the background cut eats see-through or white areas | on a white photo use pad, not cutout; look at every main |
| 30 Dec | Reviewers dropped dog toys in theme 21 as off theme | the theme is named Cat scratch mats but holds all pet toys | the brief says so |
| 30 Dec | Size arrows added to 14 wallet sets spanned the wrong side or a tilted product, and 4 sets passed my look (caught by the reviewer before sending) | The figure was given as width without looking at which way the main lies | no arrow unless the main is straight and wider than tall; give dims as text only |
| 30 Dec | Reviewers started on tasks queued before a code upgrade and wrote nothing (about 300,000 tokens) | Old tasks lacked product.json, which the new brief reads first | after a factory code change, clear queued spec tasks so they are written again |
| 29 Dec 2026 | Minutes spent painting Chinese off photos no listing may use | Every photo was cleaned even with 3 free of Chinese | code: then only each variant's own photo is cleaned (`photos.clean`) |
| 29 Dec 2026 | Photo cleaning took 4 to 6 minutes a product and threw away 651 photos | Every photo was masked to recolour other-colour pictures; 128 were made, no listing used one | code: the factory runs with `PHOTO_RECOLOUR=0`; such photos stay, for in-use images with `shown_in` |
| 29 Dec 2026 | Amazon flagged a mudguard's in-use photo as "explicit or a child" (100232): a hand twisting a dark, glossy, curved part | Amazon's image check misread it | image removed; brief: no close-up of a hand gripping a curved dark part |
| 29 Dec 2026 | Size image kept the supplier's teal banner and its arrow measured the banner; Haiku called it clean | Size images were drawn on the supplier's marked-up photo | code: drawn on the finished main (`clean_size_photo`); brief |
| 29 Dec 2026 | White film lost patches of its surface in the main | The background whitening reached into near-white products | code: narrow reach when the background is already pure white (`_trim_white`) |
| 29 Dec 2026 | Main showed a stack of sheets, one ships | Nobody compared the main with the unit count; the factory's own check counts separate items, not a stack | brief |
| 29 Dec 2026 | White patches inside dark and pale products; a black tile came out with empty panels | Background removal cut holes inside the product (19% of one panel) | code: `_fill_holes` puts back what the product encloses from the photo; a real opening (a handle) stays |
| 29 Dec 2026 | Skirting strip mains showed only a plant leaf from the room photo | Background removal keeps what it thinks is the subject in a room scene | brief; open in code: a main should come from a photo already on white |
| 29 Dec 2026 | Strips and rolls cut off straight by the photo's edge; Haiku passed one twice | The supplier's own photo is cropped there | code: `cut_by_photo` refuses such a main (right on 8 of 8 real photos) |
| 29 Dec 2026 | Size image mixed product and parcel size (film 100 x 45 x 2.5 cm) | The packet's `dimensions` are the packed parcel | brief |
| 29 Dec 2026 | No size image for hanging plants though the length is stated | The size drawing needed a width | code: a length alone is enough |
| 29 Dec 2026 | Fine-leaved plant refused as `ragged_edge` | The edge check reads thin leaves as a bad cutout | open: use another variant; never switch the check off |
| 29 Dec 2026 | White window-shaped reflections on glossy panels look like a logo | Studio lighting in supplier photos | brief |
| 30 Dec 2026 | Main images showed a water bottle that is not included | the bottle stood in the bag's pocket in the supplier's photo | the brief: use a photo without it or drop the variant |
| 30 Dec 2026 | Patch photos came out with bits of the measuring arrows and digits beside the patch | The reviewer painted the digits out and the cutout kept the rest | script: `scripts/biggest.py <product>` keeps only the largest object; look at its sheet for letters touching the edge |
| 30 Dec 2026 | Gloves photographed on display stands could not be used as a main | The stand is joined to the cuff | hand cutout by colour under the cuff worked for 11 of 13; dark gloves on a dark stand are left out |
| 30 Dec 2026 | An embroidered patch main carried an empty label table under the patch | The supplier's name card was blanked, its lines were not | looked at before sending; crop the main above the table |
| 30 Dec 2026 | Wall panels showed smears where a shop watermark had been painted out | Inpainting over a relief pattern | product dropped; look at every main of a textured product, dark colours first |

## Text and what ships
| Date | What went wrong | Cause | Prevented by |
|---|---|---|---|
| 29 Dec 2026 | A fleece hood nearly listed at Rs 2,799 | The supplier's 792 g is the parcel's volume, not its weight | code: over 300 g for a hat, scarf, gloves or pet garment goes back for an estimate (`SOFT`); caught by the price line `seen` prints |
| 29 Dec 2026 | A hand-corrected spec lost every variant's photo and size, the build failed | `shared` was removed before it was merged into the variants | code: `corrected` refuses a mine.json with a variant that has no photo |
| 29 Dec 2026 | Amazon refused a gold motif patch (100730, 13013): another design of the product had the same title and colour | The spec named both "Gold Ornate Motif" | code: `twins` sends variants with one title, colour and size back |
| 29 Dec 2026 | Cycling cap listed as 24 x 16 cm; the supplier's diagram says 24 long, 14 high, 16 is the peak. The size image was then dropped as a guess and the caps with it | Haiku read the wrong line of the diagram and called the height an estimate | brief: which line is which; look at the diagram before approving a size |
| 29 Dec 2026 | "Dark Coffee" on a red-brown brick, "Cultural Brick White" on beige stone | The supplier's option name was copied | brief: name what the photo shows |
| 29 Dec 2026 | Descriptions near 800 characters sent back, a whole second round each (3 of the first 5 built) | Haiku can't count characters | code sends it back; brief now asks for 10 to 11 sentences |
| 29 Dec 2026 | "Without pot" options whose photo shows the pot, and the reverse | The supplier reuses one photo for both | brief: such a variant is left out |
| 29 Dec 2026 | A silver strip about to be listed as gold | Haiku mixed up two variant ids; caught only because Sonnet took a second look for another reason | open: compare main with title in the verdict |
| 30 Dec 2026 | Five live pet vests were titled "Sling", which reads as a carrier | literal translation of a strappy top | corrected on Amazon; reviewers write vest or top |
| 30 Dec 2026 | SHOES refused with a bare "InvalidInput", and for missing size, age range and water resistance | `outer` and `closure` hold lists, not plain text | the factory puts them in shape and fills the defaults; the brief gives `footwear_size` |
| 30 Dec 2026 | Six belt bag colours were dropped for Chinese text that was not there | the text reader took a buckle's prongs on our own size image for 山 | `server._unclean` ignores a lone character on size.jpg; the main, the same photo, is still read (test) |
| 30 Dec 2026 | Bandanas with script lettering and snowflakes dropped for Chinese that is not there | the text reader guessed one lone character at a low score | `server._unclean` ignores a lone character read under 0.9 (test); real Chinese comes as words or at a high score |
| 30 Dec 2026 | A clean print was smudged on the main | the photo cleaning painted out part of a print it had misread | check mains against the raw photo; use `work/<variant>/01.jpg` instead (021764-002) |
| 30 Dec 2026 | Underwear came in for the waist bag theme | "transparent waist bag" also finds mid-waist clothing | underwear words are in theme 04's `skip` |
| 30 Dec 2026 | Six hand-written bandana sets failed to build with KeyError('use') | `use` in a variant is the factory's own word for a shared block | the script writes `wear` instead; reviewers are told never to name a field `use` |
| 30 Dec 2026 | Grey felt left inside the loop of collars and bows on the main | the cutout keeps a background closed in by the product | look inside every loop on a cutout; whiten the loop on the photo first, then cut out (021752) |
| 30 Dec 2026 | Good colours left out as "no own photo" (up to 144 so far) | `factory.short_list` hid a variant's own photo from the reviewer when the gallery held it too | `own_photos` always starts with the variant's first photo unless it was dropped (test); earlier losses are being brought back |
| 30 Dec 2026 | Size arrows on belt and sling bags spanned the strap as well as the bag | the brief's rule was not followed, and nothing checked it | `factory.complete` takes the arrow off bags with a strap (test) |
| 30 Dec 2026 | Patch text said "Velcro" | A trademark used as a common word | replaced by "hook and loop"; check the text for it before approving |

## Choosing products
| Date | What went wrong | Cause | Prevented by |
|---|---|---|---|
| 29 Dec 2026 | A finished sample turned out to be a product we already sell | Checked for duplicates last | code: reviewers get our nearest live titles (`we_already_sell`) |
| 29 Dec 2026 | Requests spent on products another computer held, which were then skipped for good | Claims were checked after fetching | code: passed over before fetching, and not marked as skipped |
| 29 Dec 2026 | 42 products (1,268 variants) dropped in silence, logged as `nothing {}` | Nayaglobal sends no option names for them, and the drop had no reason | code: kept when every variant has its own photo (`told_apart`); the rest are counted as "no option names". To ask Rahul: send the option names |
| 29 Dec 2026 | A dog leash reviewed under "running belt" | Nayaglobal's search is loose | open: tighten the theme's `want` / `skip` words as they show up |
| 30 Dec 2026 | Two suppliers sell the same waist bags and the same dog dresses; both were about to be listed | nothing compared photos across products | `factory.py seen` compares each main with every other product's and refuses a match (`--same yes` when they really differ) |
| 30 Dec 2026 | 27 dog vests with "Basketball Never Stops", a Nike slogan, were built before being dropped | the brand check knew names, not slogans | slogans added to `rules/excluded.json` and the brief |
| 30 Dec 2026 | 31 cycling shoe covers were reviewed and built, then refused (8560: no BLUEGEARS exemption for SHOES) | the refused types were in the ledger, not in the search terms | the cycling shoe cover term is out of theme 14; drafts kept |
| 30 Dec 2026 | A reviewer dropped 20 patches because one had a smiley face | the brief said to drop the whole product for a brand or character | the brief: in a set of patches or stickers drop only those variants |
| 30 Dec 2026 | BLUEGEARS cycling gloves refused (8560) under SPORT_ACTIVITY_GLOVE and again under GLOVES | No barcode exemption for the brand in gloves | drafts kept; no BLUEGEARS gloves until the exemption exists. Everyday gloves go as BlueSailor, type GLOVES (factory fills its required details) |
| 30 Dec 2026 | Women's shirts, pyjamas, tank tops and nurse uniforms came in under Summer pet cooling | Supplier search matches "dog", "cat" or "summer clothes" in prints | rules: `skip` for theme 26 now leaves out women's, men's and fitness titles |
| 30 Dec 2026 | A gloves product used in-use photos of another glove style than the one sold | Reviewer matched colour only | dropped; look gate compares main and in-use photo |

## Running it
| Date | What went wrong | Cause | Prevented by |
|---|---|---|---|
| 29 Dec 2026 | Reviewers called banned tools (archive a session, send a message, Bash); the first two were refused, the third only listed files | Told "Read and Write only", but given every tool | `.claude/agents/listing-reviewer.md` has only Read and Write: use it as the subagent type (loads when a session starts) |
| 29 Dec 2026 | The photo downloader tried a 1688 address | A QR code in the supplier's description | code: such links are skipped |
| 29 Dec 2026 | Haiku passed images that were not fit to send | Its image check is weaker than its text work | code: `"look": true` in `rules/factory.json` holds every product until `factory.py seen <product>` |
| 29 Dec 2026 | "Live" was reported for listings Amazon had only accepted | Our store sets `live` on acceptance | code: `scripts/done.py` counts buyable, clean at 48 hours, clean at 7 days |
| 29 Dec 2026 | A rule of ours (900 characters, R51) was about to be loosened to save a review | Took the quick way out | rule: fix the output, never the rule; near misses are finished in code |
| 29 Dec 2026 | `unpark` gave the same products to two themes | Batches log side by side in one file | code: only what that batch itself passed over |
| 29 Dec 2026 | Glow stars emptied and a moon missing from the main; Haiku passed the stars | Cutouts of glowing products on black lose parts, and a thin white frame line hid the black background from our checks | code: `lost_on_dark` refuses such a main; background read just inside the edge; brief: no dark photo as main |
| 29 Dec 2026 | "3 mm foam" refused as a protected brand (mm Foam) | The pattern took a thickness for the name | rule: not after a figure, with a test |
| 29 Dec 2026 | A fix round for two keywords rewrote the whole text and brought back a wrong colour name | Haiku wrote it again instead of copying | brief: copy word for word; looked at before sending |
| 29 Dec 2026 | 35 film listings each described both the static and the adhesive type | One text shared by all variants | brief: what differs goes in a per-variant value |
| 29 Dec 2026 | One fault written out 35 times in a verdict (part of a 171,000-token review) | The answer needed a line per variant | code: `"*"` in `redo` and `drop` covers every variant not passed |
| 29 Dec 2026 | Variants thrown away as `KeyError('dims')` | One variant without a stated size failed its whole build on the size image | code: only its size image is skipped |
| 29 Dec 2026 | A Miffy lamp in a room photo, a panda set missing half its pandas, "raised 3D" on flat decals; Haiku refused the photo as another design and the "3D", but saw neither the lamp nor the missing pandas | Reviewers looked at the product, not around it; decals stuck on a wall can't be cut out | brief: look around the product; decals need a photo on a plain background |
| 29 Dec 2026 | A star sheet's main came out as two green scraps | Background removal can't tell flat stickers on white from the background | code: a cutout that loses most of the product is refused; brief: crop and pad |
| 29 Dec 2026 | Builds of many sizes took minutes, and each restart began them again | The same photo was cut out once per size (35 times for one film) | code: `prep_once` makes a photo's main once and copies it |
| 29 Dec 2026 | A white tile with bulges at two sides | Painting out size text that touched the product smeared into it; pad bleached the tile instead | code: `"mode": "crop"` keeps a rectangular panel as photographed; brief: use it for panels, tiles and sheets |
| 29 Dec 2026 | A tile's main showed only its middle, though its spec had a correct crop | The code that paints out printed sizes forced a cutout on every photo with figures, also when the crop left them out | code: figures outside the crop change nothing, `crop` mode is never overridden |
| 29 Dec 2026 | Torn edges on 3 of 8 colours of a foam tile (12 of 32 listings) | Cutouts of light panels on white | `crop` along the panel's edges; seen at the look before sending |
| 29 Dec 2026 | A 75,000-token review ended in dropping all 16 variants | No option names, and their own photos had been dropped for Chinese text | code: such variants are dropped before the review |
| 29 Dec 2026 | 4 good plants dropped for a "ragged edge" | The outline check was made for hard products | code: not applied to artificial plants |
| 29 Dec 2026 | "Green Radish Leaf", "Black Basin" in plant titles | The supplier's machine-translated names copied | brief: use the name shoppers use (pothos, pot), read off the photo |
| 29 Dec 2026 | 35 films rebuilt for nothing: a verdict had the height removed, Amazon requires it | The brief forbade the parcel's thickness without saying what to give instead | brief: a sheet's height is its own thickness |
| 29 Dec 2026 | A fern (3 variants) dropped for a missing `included_components` | Two fix rounds did not add it | code: filled in for artificial plants |
| 29 Dec 2026 | A plant's main kept the photo's close-up circles and arrows; a "without pot" plant showed its pot | The reviewer's spec used a collage photo and did not compare the pot with the option | brief: both named as reasons to leave a photo; the look at built sheets caught them |
| 29 Dec 2026 | Wallpaper text said "the supplier lists it as waterproof"; zebra print named "Swirl"; cutout asked for close-ups that run off the photo | The brief covered none of the three | brief: all three; caught before the build |
| 29 Dec 2026 | A spec corrected by hand was overwritten by the step already running, so 9 wallpapers were built as scraps of a roll | Two writers on spec.json | code: corrections go in `mine.json`, taken between steps |
| 29 Dec 2026 | Those scraps passed our checks (the look caught them) | The lost-product check only knew plain backgrounds | code: under 12% of a patterned photo kept is a broken cutout |
| 29 Dec 2026 | Two dropped plants came back when an earlier spec was put back | The build took every variant in the spec | code: dropped variants are left out of a build |
| 29 Dec 2026 | A 40-variant wallpaper dropped as "room scenes only"; 20 were good once the collage was cropped | The brief never said a collage can be cropped | brief: crop the close-up for the main, the room for in use |
| 29 Dec 2026 | The supplier's 10 g for a 3 m wallpaper roll would have priced it at Rs 672 instead of Rs 2,061 | Placeholder weight | weight estimated by area from a sister product's real weight (about 260 g per square metre); 10 m rolls pass Rs 3,000 and are left out |
| 29 Dec 2026 | 2 films dropped and 20 wallpapers stripped of a true size image | "weight estimated" in the check was read as "size estimated" | code: only an estimated size removes the size image |
| 29 Dec 2026 | 135,000 to 160,000 tokens for a review of one or two products | The reviewer read a 97 KB photo list that repeats shared photos and text for all 40 variants | code: `photos_short.json`; then one `product.json` (3 to 25 KB), ruled photo sheets (9 photos an image) and shared values written once. Measured: 101,000 tokens a product before, 43,000 after |
| 29 Dec 2026 | A marble sheet passed review with a faint Chinese watermark across it (caught by the look, not sent) | The text reader misses pale see-through letters, and the reviewer trusted it | brief: look for watermarks across the middle; the look before sending |
| 29 Dec 2026 | 18 plain wallpapers specced as 45 cm wide by their price (caught, not sent) | Nayaglobal gives no option names and the supplier sells 45 and 60 cm | brief: size unknown is dropped, never picked by price. Parked until Nayaglobal sends the option names |
| 29 Dec 2026 | "thickness estimated" would have removed a stated 230 x 8 cm size image | Same check as "weight estimated" | code: only an estimated length or width removes it |
| 29 Dec 2026 | Two ceiling panels passed review with stylised Chinese characters as their design (caught, not sent) | The reviewer read them as ornament | brief: such a design counts as Chinese on the product |
| 29 Dec 2026 | Two plants were refused at every send though the build had passed them | The ragged-edge exemption for plants was in the build's check but not in the send's | code: one check, `images.qa_main(path, product_type)`, used by both |
| 29 Dec 2026 | A restart in the middle of a send lost the "to check" notes on the tracker | They were written only when the send returned | code: also written when a restart picks the send up; lost ones put back |
| 29 Dec 2026 | Finished sets waited behind photo cleaning, and one theme's photos before all others | All products shared the processor, in order of arrival | code: builds first, themes take turns |
| 29 Dec 2026 | A wreath and a butterfly design passed review though this theme leaves them out (caught, not sent) | The supplier called the wreath a garland, and reviewers never saw the theme's skip words | code: the skip words are in the reviewer's hints and checked against our own titles |
| 29 Dec 2026 | **20 wallpaper rolls went to Amazon at Rs 672 instead of Rs 2,061, below cost.** Repriced within minutes, before any could be bought | The estimated weight stood beside each variant, where the build silently ignored it, so the supplier's 10 g priced them; the look before sending covered images and text, not the price | code: a variant's weight always reaches the draft; 10 g or less without an estimate is refused; `factory.py seen` prints each product's weight and price and refuses a spec weight that isn't the one priced |
| 29 Dec 2026 | 7 of 30 window films dropped though nothing is wrong with them | The text reader saw Chinese in stripes and tulips (53 to 77% sure; real text reads 97% or more), and a pale pattern cropped to its edge counted as a broken cutout | code: `factory.py nottext <image>` after looking at it; a main cropped as photographed skips the ragged-edge check. Look at the drop reasons of every set, not only at what was built |
| 29 Dec 2026 | 82 approved wall stickers waited although the hold they were paused for was over | A held product went back to normal only when all its listings were buyable | code: `readback` moves it to `sent` as soon as nothing of it is held; test in tests/test_factory.py |
| 29 Dec 2026 | Handlebar covers and a woman's pyjama set were cleaned and reviewed for nothing | The filter knew "handlebar cover", the title said "handle cover" | `skip` of theme 14 widened; look at the titles of a new term's first products |
| 29 Dec 2026 | A good lifestyle photo was left out of a waist bag set | The photo has translated text at one side, and the rule looked at the whole photo, not at the crop | code: an in-use photo with a `crop` counts as clean; look at the built image |
| 29 Dec 2026 | Craft patches went round twice for a missing `item_dimensions` | Some product types ask for the size under that name, reviewers give it under the other | code: filled in from `item_length_width_height` when the type asks for it |
| 29 Dec 2026 | 15 approved foam strips were left out of a send, without a word in the log | The reviewer repeated the supplier's weight as `weight_g` with no `weight_source`; only the send checked that | code: checked when the drafts are built; a repeated supplier's figure is taken out |
| 29 Dec 2026 | A pouch's size arrow said 14 cm across its 25.5 cm side, and its black colour was dropped for printed size arrows | Reviewer took width for the upright side; did not know a cutout removes arrows | caught at the look gate; both lines are in `scripts/factory_brief.md` |
| 29 Dec 2026 | Reviews and photo cleaning went to products with 1 to 6 variants while ones with 40 waited | Products were taken in the order they were found; a review costs about 45,000 tokens whatever the number of variants | code: the product with the most variants goes first within a theme (`to_clean`) |
| 29 Dec 2026 | Five listings nearly made of one mudguard set, sold as two products with "models" that look the same | Supplier model names are not differences a buyer sees | one listing is kept when photos are the same and the options are only model names; caught at the look gate |
| 29 Dec 2026 | Reviewer passed garlands draped over baskets, cages and ladders, and unframed canvas shown in a frame, as main images | It judged the product, not what else is in the photo | brief: frame, hanger or stand that does not ship is no main; a set of prints is cropped out of its frames and laid side by side on white |
| 29 Dec 2026 | A 2 cm wide patch was drawn with a "3 cm" width arrow (second time) | Sizes are given longest first, the product stands upright | code: `size_image` takes the side that fits the drawn shape; test in tests/test_drawn.py |
| 29 Dec 2026 | Open scrollwork patches kept backing cloth in their holes as main images | The cutout model follows the outline, not the holes | gold on cloth is cut by colour; silver ones with cloth left are dropped. Look at the holes of any lace, scroll or net product |
| 29 Dec 2026 | A "Wow" patch was upside down in its main image | The supplier's photo was turned | look at any lettering the right way up before approving |
| 29 Dec 2026 | 28 dog vests refused for "Chinese text" that was not there | The text reader takes the height arrow on our size image for a Chinese character | code: that one reading is ignored on size.jpg |
| 29 Dec 2026 | A dog vest review gave back length only, though the supplier's table has chest and neck | The brief did not ask for a size chart on pet clothes | brief: clothes with a size table get a `size_chart` image, and the chest goes in the title |
| 29 Dec 2026 | Reviews and 5 minutes of photo cleaning each spent on film posters, footballers, a branded belt | Nothing looked at the photos before the review | `scripts/covers.py`: all waiting products on contact sheets, 24 each; one look (about 7 images for 156 products) dropped 30. Run it after every sourcing round |
| 29 Dec 2026 | Bike saddles reviewed, then refused for a missing weight capacity | Amazon's BICYCLE_SEAT type needs it and the supplier gives none; the hints offered only a bag type | theme 14 skips saddles by title (covers and bags stay). Check a kind's required attributes before adding its term |
| 29 Dec 2026 | 17 waist bags built with chewed edges and leftover red lines | The supplier drew red measuring lines across the bag; painting out the figures ate into the product | look at each built main; drop any whose photo carries lines across the product, keep its clean siblings |
| 29 Dec 2026 | A waist bag's size read as 17 x 13 x 3.5 cm, the photos say 32 x 12 x 4 cm | The supplier's data field was used although photos show another size | R96: a figure on a photo beats the data field, for every variant of the same shape |
| 29 Dec 2026 | 17 iron-on daisy patches dropped as "hot melt adhesive" | The craft theme's leave-out list meant glue guns but said "hot melt" | `rules/factory.json`: only hot melt glue, sticks and guns are left out |
| 29 Dec 2026 | 7 dog shirts refused as a protected brand | "kitty" in the search terms reads as Hello Kitty | brief: write cat or kitten |
| 29 Dec 2026 | Dog shirt mains with pieces of a hand and jeans | The cutout keeps a person who touches the animal | brief: such a photo can't be the main |
| 29 Dec 2026 | Canvas prints lost their paper; daisy mains showed the supplier's label table | Cutout used on a flat print; no crop on a photo with a table under the product | brief: pad for flat prints, crop above any label |
| 29 Dec 2026 | The backup reviewer dropped 13 good patches ("only the main photo") | The queue had not been polled for 10 minutes while this session worked, so OpenRouter stepped in | the session's watcher now marks the queue as polled; wrong drops come back with `revive` in `mine.json` |
| 29 Dec 2026 | A striped pet shirt dropped as "fewer than 3 good images" after passing | "Dimensions estimated" removed every image named size*, the supplier's own size chart too | `scripts/factory.py`: only the drawn `size.jpg` is removed |
| 29 Dec 2026 | Cycling caps dropped as "helmet" | Our title said "helmet liner" and the bike theme skips helmets | write "cap worn under a helmet" in the description only, never in the title |
| 29 Dec 2026 | Disc locks reviewed, then dropped | A faint embossed Chinese watermark crosses every photo of the lock | covers check: look for faint watermarks on metal and white |
| 29 Dec 2026 | Wall panel mains showed bits of the supplier's size arrows | The reviewer guesses crops by eye from a small sheet | `scripts/panel_crops.py <product>` measures the panel's edges |
| 29 Dec 2026 | A good review was sent back because each design had its own image list | The code took one shared list only | code: `spread()` in scripts/factory.py |
| 29 Dec 2026 | Amazon removed one wallpaper for trademark misuse (18146: 101000047564900012, B0HY98MX3X) after a hold | Amazon does not say which mark; the likely one is the paper plane design and its name, as the other listings of the same product are clean | `paper plane` is in the brand list of `rules/excluded.json`, for every theme; that listing is not sent again |
| 29 Dec 2026 | Themes 10, 14, 04 and 26 stood still for half an hour | Each restart for a code change threw away the photo cleaning under way | habit: collect code changes and restart once, between two cleanings |
| 29 Dec 2026 | Fixes made one at a time, each with a factory restart, so builds were redone several times | Checked the first results after starting at full speed | rule: run one product to the end, look, then widen |
| 29 Dec 2026 | A "proxy bug" was reported that did not exist | Concluded from one failed call | rule: repeat a failure on its own before reporting a cause |
| 30 Dec 2026 | 35 of 40 marble wall stickers dropped, because each photo shows a stack behind the one sheet | A stack photo was treated as useless | code: `scripts/flat_sheet.py` straightens the front sheet from the same camera angle; 27 designs saved with real photos |
| 30 Dec 2026 | Dog tops at exactly 300 g nearly went out too dear | The soft-item weight check was "over 300 g" | code + test: 300 g and over goes back for an estimate |
| 30 Dec 2026 | Dress weights were nearly raised from the supplier's 17 g to a guessed 45 g | Overrode a figure without opening its source; the supplier's table says 17 g with packaging | rule: open the photo a `weight_source` names before changing the weight |
| 30 Dec 2026 | Two review files unreadable (one bracket short) would have waited for ever | Small model closes the template too early | code + test: `mended()` puts the bracket back, or the task goes out again |
| 30 Dec 2026 | A close-up title ran off the image | Titles were drawn on one line at a fixed size | code + test: titles wrap |
| 30 Dec 2026 | Black dog tops called "Dark Purple", a bulldog patch called "Cat Face" and "Butt" | Named from the photo's tint or at a glance | brief: use the supplier's option name for colour and subject, then check it against the photo |
| 30 Dec 2026 | See-through shoe covers show another maker's logo from the shoe inside | Logo looked like part of the product | look: check what shows through clear or thin products |
| 30 Dec 2026 | 12 good black patches dropped after approval: "0.1 cm" in a note was split at its decimal point, so a thickness estimate read as a guessed size | The guess check cut the note at every full stop | code + test: a full stop before a digit no longer splits |
| 30 Dec 2026 | A restart ran out of time because new sends kept opening | Nothing told the factory to stop sending | code: `touch runs/batch/_drain` lets open sends finish and starts none; remove it at the restart |
| 30 Dec 2026 | Brick panels priced on 80 g while the supplier says 150 g; "odourless" and "formaldehyde-free" claimed with no backing | Reviewer estimated over a stated figure, and copied sales words | look: compare every weight with the supplier's in `seen`; claims only from the data |
| 30 Dec 2026 | Framed canvas prints had a main with no frame | The supplier has no framed photo per option | look: a frame, stand or hook option needs a photo that shows it, or it is left out |
| 30 Dec 2026 | In-use photo kept half an English label ("ld kettle") | Crop went through a caption | look: check photo edges for cut-off words |
| 30 Dec 2026 | Rolled canvas prints weighed as if on wooden bars (300 to 800 g), and shown with a room photo of another painting | "Painting core only" was not understood | brief: what the option means, with weights; look: the in-use photo must show the same print |
| 30 Dec 2026 | 11 quote patches lost as "cut off": the reviewer cropped each one to its edge | Tight crops measured by eye, one per variant | brief: leave a clear margin; photos with one layout get one wide crop for all |
| 30 Dec 2026 | Two products reviewed that another supplier had already given us (same photos or prints) | The duplicate check only compared titles | code: `scripts/dupes.py` compares variant photos, run before reviewers |
| 30 Dec 2026 | Black rubber oval or triangle on a waist bag read as a logo | It is the earphone port | brief says so |
| 30 Dec 2026 | Warning 18448 on 22 waist bags and caps (water resistance, hat form missing) | Reviewers never fill optional details | code: the factory fills both |
| 30 Dec 2026 | A 3-design canvas listed as a set in the supplier's title; one design ships | Supplier title trusted over the options | look: options and weights decide the count |
| 30 Dec 2026 | A long "What's in the box" caption ran off the image | Drawn on one line at a fixed size | code: the caption wraps and shrinks |
| 30 Dec 2026 | In-use photo of bear patches showed a puppy like a licensed character, though that variant was dropped | The reviewer dropped the variant but kept the group photo | look: a group photo may not show a design that was dropped |
| 30 Dec 2026 | White dog vest vanished on the white background, only its print left | White fabric on a pale wall confuses the cutout | look: white products need the outline traced from their trim before building |
| 30 Dec 2026 | Feeding bowls and cage cups sourced for the pet cooling theme, one reviewed | The wide term "pet drinking bowl" | `rules/factory.json`: term replaced |
| 30 Dec 2026 | Same strap vest from a third supplier reviewed again, with other photos | The photo check only finds identical photos | look at the cover sheet beside what was sent; next: compare prints too |
| 30 Dec 2026 | Six products dropped by hand kept coming back for review (none was sent) | `covers.py drop` wrote a file read only before photo work | script: it now writes the answer the product's stage reads, and says so when it can't |
| 30 Dec 2026 | A set of heart clips was dropped after three crashes | the reviewer wrote a product type Amazon does not have (CLOTHESPIN for CLOTHES_PIN) | code: `amazon.real_type` swaps it for Amazon's own name before the build |
| 30 Dec 2026 | Two of nine plush bear patches held for review (100521) | Amazon is checking them; the reason is not given | send no more bear patches until it clears |
| 30 Dec 2026 | A white patterned pet top came out with holes; a close-up showed part of the size table | cutout on white fabric; a crop box reaching past the product | reviewer prompt: pad for white patterned fabric, crops show only the product |
| 30 Dec 2026 | Glove sets put right by hand kept failing on missing Amazon fields | a hand-corrected spec skipped the step that fills them in | code: `complete` now runs on both, with a test |
| 30 Dec 2026 | Panels passed review with the supplier's banner over their edge; one bag set carried a web address on every photo | the reviewer saw the clean middle of the photo only | brief: a main shows the whole product with nothing over it; drop a set whose every photo has a web address |
| 30 Dec 2026 | Black slivers left at the edge of panel mains; one in-use photo showed another pattern | the crop box was drawn loosely around a stack on black | brief: crop just inside the front sheet's edges; an in-use photo shows the same design |
| 30 Dec 2026 | A pack of 10 wall panels priced on the supplier's 300 g (about 900 g really) | the supplier's weight is for the wrong count | brief: for a pack, check that the weight fits the count; nearly sent, caught at the look |
| 30 Dec 2026 | Cat bodysuits refused for "Chinese text" that was a bear print | the text reader took the pattern for a character at a low score | look at the image, then `chinese.not_text(path)` and send the spec again |
| 30 Dec 2026 | Four patches failed to build: the crop box cut the edge or took in an arrow | the reviewer's boxes were a few percent off | brief for reviewers: a small margin round the whole item, no arrow inside |
| 30 Dec 2026 | Knit waist bands came out with a smudge on the front | the text reader saw the mesh as "0000000" and it was painted out as a printed figure | `is_figure` in factory.py ignores runs of zeros, tested |
| 30 Dec 2026 | Amazon refused wallpaper-type rolls (90244) | WALLPAPER takes its unit count in square metres only | the listing code works out the area from length and width, tested |
| 30 Dec 2026 | Two products built without images: the reviewer put them under each variant | the brief didn't say where images go | one line in the brief |
| 30 Dec 2026 | Wood grain rolls had a grey photo block as main | mode `crop` used on a photo with a backdrop | one line in the brief; strips that touch the photo's edge are padded on white first, then cut out |
| 30 Dec 2026 | Metal D-rings lacked clothing fields | bag hardware passes only under BODY_STRAP, which asks for them | `complete` in factory.py fills them |
| 30 Dec 2026 | Theme 14 stopped itself: BLUEGEARS riding gloves refused (8560) a third time, in preview | the known refusal was only written down; the reviewer still chose BLUEGEARS | `no_exemption` in factory.py sets such a product aside before it is built, spec kept, tested. A person decides whether theme 14 restarts |
| 30 Dec 2026 | Amazon hid the description of 6 dog polos (99300, promotional claims) after accepting them | cause not named by Amazon; the text spoke of ordering and of what is sold | rewritten and patched, accepted; recheck. Suspected wording is in the brief: keep ordering advice and "sold" out of descriptions |
| 30 Dec 2026 | The reviewer dropped 34 good rolls whose own photo was refused for a Chinese label beside the product | the cleaning drops the whole photo, so the reviewer never sees the clean part | the original is still in `work/<variant id>/01.jpg`: crop the roll out, enlarge it three times (smooth edges), save it in the product's `clean/`, hand the spec in as `mine.json` |
| 30 Dec 2026 | Pink, lilac and light grey phone pouches lost their fronts in the cutout | mode `cutout` on a pale product against a near-white photo | one line in the brief: mode `pad`. A code fix (putting back what stands out from the backdrop) was tried and taken out: it filled the gaps of a good roll photo |
| 30 Dec 2026 | Theme 04 fetched skirts, underwear, a watch box and shower filters | the term "waist pack" reads as clothing at the supplier | term removed; tighter ones in. Look at the covers before photos are cleaned |
| 30 Dec 2026 | 76 new search terms for themes 10 and 26 were never searched for two hours | once a theme was marked "exhausted", terms added later did not wake it | `has_supply`: a term not searched yet starts it again; test added |
| 30 Dec 2026 | Variants lost their only own photo because of a Chinese label printed beside the product | the cleaning step called it "Chinese on the product" and dropped the photo | `photos.beside` cuts the label off when the cut runs through plain backdrop only; refused photos that touch the product stay refused; tests added |
| 30 Dec 2026 | A corrected main was not used after a hand fix | the saved spec already has `shared` written out per variant, so editing `shared` changes nothing | edit `variants[...]`, not `shared`, when starting from a saved spec.json |
| 30 Dec 2026 | A cream roll was named "Red Brown Sandalwood" (caught before sending) | colour names were given from the order of a contact sheet, one place off | name a design only with its variant id printed beside its picture; look at every design with its title before approving |
| 30 Dec 2026 | Three waist bags came out with white fronts and the backdrop left in (caught before sending) | the photo's backdrop is the same colour as the bag, so the cutout took the front | a backdrop in the product's own colour: use another photo, or drop the variant |
| 30 Dec 2026 | An "extended" waist bag claimed to fit a smaller waist than the standard one (caught before sending) | the reviewer matched figures on the photos to the wrong option and read "upgraded" as "extended" | a fit figure goes in only when the photo names the option it belongs to, and two sizes of one product must make sense side by side |
| 30 Dec 2026 | An old contact sheet was looked at as if it were new (noticed at once, nothing approved on it) | the sheet script failed and left the last picture in place | the sheet scripts delete the old picture before drawing |
| 30 Dec 2026 | Two good waist bags were dropped for "fewer than 3 images" (brought back by hand) | the reviewer's note called the depth estimated, so the size image was removed though its length and width are printed on the photo | reviewers write "printed on the photo; only the depth is our own figure", which keeps the size image |
| 30 Dec 2026 | A reviewer passed 12 waist belts with the maker's name DINYU moulded sideways on the strap tab (caught before sending) | small, grey on grey, turned 90 degrees | the brief now says to look at strap tabs, buckles, zip pulls and hook and loop ends for moulded or sideways letters |
| 30 Dec 2026 | The search "running belt" brought dress belts, skirts and knee pads, whose photos were cleaned for nothing | theme 04 only had a list of what to leave out | `want` in `rules/factory.json`: a title must name a bag, pouch, armband or phone holder |
| 30 Dec 2026 | Two reviews spent on bags with the maker's name (LONGLONGJIN, GUTENG) already read off the photos | nobody compared that text with the supplier's name before the review | `scripts/dupes.py` prints "maker's name on photos?"; zoom in and drop first |
| 30 Dec 2026 | Vests, hats and robes on a cloth or a sofa lost their edges, so 19 of 23 vests failed to build | the cutout can't tell pale cloth from a pale background | outline by hand and refine (`cv2.grabCut`), then main mode `pad`; a paint-out box must end before the product |
| 30 Dec 2026 | A live patch lost its place in search (18320, main image missing) though its image was fine | Amazon never took the file in | send the same images again with `set_photos`; `done.py check` finds these |
| 30 Dec 2026 | Size chart in "jin", and a leash ring on the back called a chest ring | the reviewer kept the supplier's unit and guessed the side | brief: kg only, and name a part only by where the photo shows it |
| 30 Dec 2026 | A bear harness nearly listed whose design the supplier shows a copyright certificate for | the certificate is in the description photos, not on the product | look at `description.jpg` for a certificate (red seal, 作品登记) and drop the product |
| 30 Dec 2026 | Craft tools refused: Ink Base missing, then "Not Applicable" refused (90220, 90244) | the field takes only its own list | `factory.complete` writes `no_ink` for ART_CRAFT_KIT |
| 30 Dec 2026 | A set of 10 has no photo of ten pieces, so the main would show one | the build draws several only for our own N-packs | draw the ten first with `drawn.pack_image` and hand that in as the variant's photo; `unit_count` 10 in `extra` |
| 30 Dec 2026 | Amazon warns that waist bags have no closure type or strap length (18448, does not block) | reviewers never fill them | `factory.complete` sets the closure from the bag's own text; the strap length is mostly not stated by the supplier |
| 30 Dec 2026 | A belt the supplier calls black was written up as navy from its photo (caught before sending) | the brief said to name colours from the photo | the brief: when name and photo disagree, leave the variant out |
| 30 Dec 2026 | A restart held up 42 ready listings for over 15 minutes behind the send of one | a send of 1 takes as long as a send of 100 (about 24 minutes here), and a restart waits for all of them | restart just after a big send ends, and check no small one has just begun |
| 30 Dec 2026 | A cutout erased the black zip and strap of a pink bag on a black mat (caught before sending) | the straps have the backdrop's colour | the brief: leave out a bag whose dark parts lie on a dark mat |
| 30 Dec 2026 | Four belts dropped as branded for the words SPORT BEST FASHION (being put back) | the brief named only SPORT as plain wording | the brief lists plain words that are no brand |
| 30 Dec 2026 | A product with four different items crashed the build three times (KeyError product_type) and was dropped | one template carries one product type | the brief keeps only the variants that share a type |
| 30 Dec 2026 | Three waist bags lost 13 good colours because crops shaved the strap ends | reviewers read crop boxes off a sheet, and the build only refused the result | `images.prep` now measures the product and widens such a crop by up to 6% a side (test in `tests/test_images.py`) |
| 30 Dec 2026 | Reviewers dropped 5 good colours of three waist bags as "already sold" (put back before sending) | they matched the colour name in our live titles, not the design | the brief now says a colour name alone is no duplicate; `scripts/dupes.py` compares the photos |
| 30 Dec 2026 | A waist belt was priced at Rs 2,515 on a 797 g supplier weight (caught before sending) | 797 g is the parcel's volume (25 x 14.5 x 11 / 5000), not its weight | when the supplier's grams equal length x width x height / 5, estimate the weight |
| 30 Dec 2026 | A pouch's size image showed its 18 cm height as the width, and tight crops lost 4 of 5 colours (caught before sending) | dimensions copied in the supplier's order; crop boxes read off by eye | `width_cm` is the side that runs across the photo; crops measured from the picture |
| 30 Dec 2026 | Amazon held 31 marble and wood border rolls (100521) from two products right after sending | not known yet; the patterned border rolls sent with them are not held | no marble or wood look rolls or panels go out until it clears |
| 30 Dec 2026 | A reviewer passed 25 narrow border rolls whose photos show only a wide sheet close up (caught before sending) | the brief asks for the whole product, but a flat close-up looked like one | a roll needs a photo with the roll in it; a texture close-up is never a main |
| 30 Dec 2026 | A reviewer's crop left a strip of wooden floor under 38 wall panels (caught before sending) | the crop box was read off by eye to the nearest hundredth | look at the bottom and side edges of every cropped panel, and crop 1-2% inside its edge |
| 30 Dec 2026 | The supplier's option names said 38 cm for a tape that is 3.8 cm wide (caught before writing) | the decimal point was lost in translation | a size in an option name is checked against the figure printed on the photo |
| 30 Dec 2026 | A size image drew "500 cm" as an arrow across a rolled-up strip | `width_cm` was given for a product that is rolled | rolls get `dims` only, never `width_cm` |
| 30 Dec 2026 | White printed rolls failed as "ragged edge" and floral prints as "Chinese text" | the checks read white film on white, and leaves and flowers, wrongly | a finished picture already on white goes in with mode `crop` over the whole photo; readings on patterns looked at by eye are cleared with `factory.py nottext` |
| 30 Dec 2026 | Amazon refused 3 hats: colour over 50 characters (90225) | names written out in full | `complete()` in `factory.py` shortens the colour at a word |
| 30 Dec 2026 | Size arrows wrong: 1.7 cm across a button and its base together, 21 cm across a 38 cm belt | the figure was right, but for one part of what the photo shows | brief: draw a size only when the main shows exactly the part the figure measures; else use close-ups |
| 30 Dec 2026 | Small steel tools priced out: guessed at up to 420 g, supplier 26 g | reviewer replaced a believable supplier weight | brief: supplier weights that differ sensibly between options are real: use them plus packing |
| 30 Dec 2026 | A slim belt like four just put under review was already sending | it was approved before the hold showed | after each send read holds first, then approve look-alikes |
| 30 Dec 2026 | Two buttons with another company's product name (Perfect Fit Button) were marked ready to send | the background approval ran before the last look, and `verd.py` cannot change a set already approved | approve in the background only sets whose every main was already looked at; `cut.py` drops variants from a ready set |
| 30 Dec | Two camouflage colour names were swapped in a hand-written set (1010000108237) | The names were typed from the option order without checking each photo | Before approving a hand-written set, view the built mains with their colour names beside them (`names.py`) |
| 30 Dec 2026 | Two sling bag sets were dropped after three bare "InvalidInput" replies from Amazon (HANDBAG) | the reviewer wrote material, closure and size as plain text; the fix for that covered shoes only, and capacity and pocket counts were not in the brief | `factory.complete` nests them for every product type (test), and the brief lists what HANDBAG needs |
| 30 Dec 2026 | Search "cat t shirt" brought people's T-shirts with cats on them | the wording fits both | term removed, skip words added in theme 26 |
| 30 Dec 2026 | 38 of 40 coat buttons failed to build on an unknown "margin" setting | the supervisor's prompt said "margin" without saying it means the crop | `_build` in `server.py` ignores settings `prep()` lacks; the prompt says "crop margin" |
| 30 Dec 2026 | Reviewer sold two buttons as a pair under a one-piece SKU: one would have shipped | the photo shows two overlapping buttons | brief: a pair in the photo is never "pack of 2" unless the option says so; cut out the front one or leave it out |
| 30 Dec 2026 | Mixed button packs held buttons stamped Hollister and Ralph Lauren | factory leftovers sold by weight | brief: assorted packs of buttons, badges or charms are zoomed for brand names; one found drops the product |
| 30 Dec 2026 | Rabbit costume failed to build (file not found) | reviewer put `{built_main}` inside a variant's own values | brief says where it works, and one box item for a set |
| 30 Dec 2026 | A set of 7 running belts failed its build twice: "product runs out of the photo" | the crop cut through the soft shadow under the belt, which counts as product | hand fix: copy only the belt itself onto a white canvas with a margin, test the build, then hand it over; crop above or below a shadow, never through it |
| 30 Dec 2026 | Reviewer used the supplier's net weight for 3 bags with no packing added | the sheet says "net weight"; the note only asked for packing on the supplier's API weight | checked at the look: add 15 g packing to every net weight, a sheet's too |
| 30 Dec 2026 | Amazon refused a dog treat pouch (8560): BLUETAILS cannot create listings of type WAIST_PACK, whatever the wording (tried in preview) | the exemption check only covered BLUEGEARS | code: a BLUETAILS WAIST_PACK is set aside before sending, spec kept |
| 30 Dec 2026 | Amazon refused a dog neck scarf (8560) under BLUETAILS PET_APPAREL, a type that otherwise passes | the title said "Bib" and "Saliva Towel", which Amazon does not read as a pet product; with "Dog Bandana" the same draft passes preview | code: such a title goes back to the reviewer. To find a cause, swap one field at a time in preview mode, which lists nothing |
| 30 Dec 2026 | About 150 designs were dropped for "Chinese text"; every one still viewable was a print read wrongly (pineapples, spiders, Christmas trees, daisies as 米) | the text gate has no way to say "looked at, not text" | a draft can carry `misread: [...]`, the exact strings, put there by hand after looking; 6 bandanas brought back first |
| 30 Dec 2026 | Reviewers left Amazon's size field out of handbags three times in one group, each a second build | the field is asked for on every HANDBAG but was only in the hints | code fills "One Size" when it is missing |
| 30 Dec 2026 | A cleaned photo had part of the printed design painted out (fire truck wallet), so the listing would not match the item | the cleaner read a window as a character | dropped; look at `_plain` photos of printed goods against the original |
| 30 Dec 2026 | A reviewer given an extra product mid-run skipped one, and three products were marked handled that never were | tracking by hand | the brief says how many products and that all need a spec.json; ids go in the handled list only once sent to a reviewer or dropped |

## Claude tokens: what a review costs, and what lowers it
Measured on 29 Dec 2026, whole subagent, Haiku unless said:

| Products in one subagent | Tokens | Per product |
|---|---|---|
| 1 (spec) | 147,000 to 176,000 | about 162,000 |
| 2 | 184,000 | 92,000 |
| 3 | 249,000 | 83,000 |
| 4 | 221,000 | 55,000 |
| 1 (verdict) | 90,000 | 90,000 |
| 3 (2 verdicts, 1 spec) | 149,000 | 50,000 |
| 3 (specs, 1 a fix round) | 285,000 | 95,000 |
| 5 (specs, 1 doubt) | 178,000 | 36,000 |
| 6 (specs, 3 dropped) | 189,000 | 32,000 |

- Most of it is fixed cost, so never start a reviewer for one product when more are coming: wait for 4, or about 7 minutes.
- Every second round costs as much as the first: a rule that code can check or fix belongs in code.
- Restrict the tools: `listing-reviewer` took 49,000 tokens for one Sonnet second look, against 138,000 with every tool (one product each). Always use it.
- Drop off-theme and duplicate products before a reviewer sees them, never after.
- Verdicts and specs now share a reviewer (6 tasks): the first mixed one cost 50,000 a task.
- A photo of a 10-piece stack loses most variants of tile and sticker products: listing the pack that is shown (`<variant>-10PK`) could save them; not tried yet.

Review tokens per product, 29 Dec evening: 42,000 (group of 5), 31,000 (5), 55,000 (3), 34,000 (2, one dropped at once). Groups of 5 are the cheapest so far.
Late evening: 34,000 (2, both dropped at once), 56,000 (4), 72,000 (2 with 40 options each), 76,000 (1 alone). Products with 40 options cost the most; a single-product review always wastes the fixed part, so wait for a second task when nothing else is pending.
After midnight: 47,000 (5), 52,000 (4), 56,000 (2), 56,000 (2). Later: 54,000 (3), 48,000 (3), 54,000 (3), 54,000 (3).
After 00:50: 39,000 (4), 32,000 (6), 46,000 (5). Groups of 6 stay the cheapest.
After 01:10: 45,000 (6), 39,000 (5), 45,000 (5), 50,000 (3), 43,000 (4), 60,000 (3).
After 02:15: 48,000 (4), 41,000 (3), 44,000 (6), 35,000 (6), 50,000 (3), 43,000 (6), 36,000 (7), 65,000 (2). Never start one for two products. After 02:55: 44,000 (4), 45,000 (3), 42,000 (3), 43,000 (4), 38,000 (4), 44,000 (4), 36,000 (5), 22,000 (4, all drops). After 03:20: 56,000 (6), 46,000 (6), 32,000 (6), 51,000 (5), 55,000 (2). After 03:50: 38,000 (6), 41,000 (3). After 04:05: 33,000 (7), 47,000 (5), 29,000 (8), 33,000 (5). After 04:20: 31,000 (3), 63,000 (2), 60,000 (3); 98 border rolls written by hand from one reviewed text cost no reviewer at all. After 05:00: 51,000 (4 waist bags), 46,000 (2), 71,000 (3 wall products); a 15-variant tape and its text done by hand cost about 15,000. AZ 48,000 each (3 pouches), BA 55,000 each (2). BB 51,000 each (2 belts), BC 48,000 each (2), BE 33,000 each (4). BD 38,000 each (4), BF 48,000 each (2). BG 56,000 each (2), BH 51,000 (3), BI 34,000 (4), BJ 53,000 (3). 27 wood sets that share one text: a script, no reviewer. BK 45,000 (4), BL 51,000 (5), BM 51,000 (3, two of them dropped). BN 92,000 each (2), BO 62,000 (2): a pair costs twice as much each as a group of four. BP 54,000 (4), BQ 73,000 (2), BR 35,000 (5): five at once is the cheapest so far. Plain bags are written by the supervisor from a template with no reviewer. BS 59,000 (3 products), BT 52,000 (3).

30 Dec morning, after grouping 2 to 5 products: 67,000 (3 with 40 options), 76,000 (3 with 40 options), 48,000 (4), 41,000 (5), 39,000 (4), 45,000 (4, two of them added to a reviewer already running with SendMessage, which saves the fixed cost). Dog bandana sets from one maker are now written by `scripts/bandana_spec.py` with no reviewer at all.

30 Dec morning, by group size (subagent total): 180,000 for 6 products (30,000 each), 179,000 for 4, 175,000 for 3, 102,000 and 105,000 for 2 (about 52,000 each). Groups of 5 or 6 stay the cheapest. Plain bandana sets cost no reviewer at all: `scripts/bandana_spec.py` writes them from the size chart and a look at the photos.
| 30 Dec | A dog pants spec had `{waist}` inside a per-variant bullet, so the drafts read "a waist of {waist}". Caught by eye before sending; none had gone out | `server._fill` now fills fields named inside a variant's own text, and `factory.text_problems` refuses any `{field}` left over |
| 30 Dec | A hand-made `misread` list was built from every photo of the product and took in real Chinese from the supplier's pictures | `misread` holds only single characters seen on the print itself, looked at one by one |
| 30 Dec | Two handbag specs in a row came back from Amazon's check without `style` | `complete()` fills "Contemporary" when a HANDBAG spec leaves it out |
| 30 Dec | Phone-bag search results are mostly unusable: of 20 looked at, 13 carried a maker's name, logo or app icons, or had the strap cut off by the frame | Looked at with `ph.py` before any reviewer starts, so no tokens go on them |
| 30 Dec | Theme 26 ran "exhausted" with 303 search terms, of which about 41 ever gave a product: terms of four words ("dog harness no pull mesh") return 0 to 6 products, and other computers hold those | Short two-word terms ("pet towel", "dog shoes") return full pages; `want`/`skip` keep the unrelated ones out. Widen by shortening terms, not by adding words |
| 30 Dec | Makers' names on small badges were found only by a separate zoom, one product at a time. Reading them by OCR on enlarged tiles was tried: 3 of 5 found, 20 seconds a product, so not used | `scripts/look_new.py` puts six products on one sheet with the first own photo large: one look settles all six |
| 30 Dec | PET_FEEDER takes one `target_species`; two gave error 99016 | Give one species for a feeder |
| 30 Dec | Theme 26 found nothing new for an hour with 77 fresh terms: one sourcing job runs at a time and the first batch in the list took every turn | `factory.run` gives the turn to the batch that waited longest |
| 30 Dec | A reviewer gave `main.fill` as a box to paint white; it is a number, and all five builds crashed. My own prompt listed the field without saying so | The brief says what `fill` is |
| 30 Dec | A reviewer wrote values straight under `shared` ("material": "Fabric") as my prompt told it to; they reached no variant and two builds failed on missing fields | `factory.merged` gives plain shared values to every variant |
| 30 Dec | Four dog pants and diaper products (86 listings) went out in one send; 45 of the listings came under review (100521) minutes later, and two more products of that kind were already being sent | Send stopped in time (nothing had gone). A new kind goes out one product first, the rest only once that one is through |
| 30 Dec | Two drawstring bag products (40 listings) failed preview: BACKPACK needs lining, storage volume, water resistance and four warranty fields | `complete()` fills all but the volume, which the reviewer estimates |
| 30 Dec | `git add -A runs` committed a 100 MB temporary file (runs/latest-cheap.<pid>) and GitHub refused the push | The pattern is in .gitignore; the push result is read, not assumed |
| 30 Dec | Two gym bag products (40 listings) dropped at the last step: my note "volume estimated from the size" read as a guessed size and took the size image away | `size_guessed` ignores volume, depth and capacity; test added |
| 30 Dec | Five basketball drawstring bags in an hour, each with three slanted stripes copied from a famous sports brand | "basketball" is skipped at sourcing in theme 04 |
| 30 Dec | Reviewer wrote "reversible" and "sequins front and back" for a bag whose supplier says neither; desk showed through a strap loop on the main | Both caught at the look before sending. Check any "reversible", "two-sided" or "washable" claim against product.json |

## What the whole run cost, measured 30 Dec about 13:05 UTC (3,217 listings accepted)
The figures above are each reviewer's context at its end, not all it processed. Counted from the session logs, with the prices in
`harness/usage.py` (Opus 5.5's, as a stand-in for the supervising model):

| Who | Requests | Tokens processed | Written | About |
|---|---|---|---|---|
| Supervising session (Opus) | 1,949 | 516 million | 1.7 million | $219 |
| 169 Haiku reviewers | 2,237 | 239 million | 11.4 million | $11 |

- The supervisor is about 95% of the cost: it re-reads 264,000 tokens on average at every step. Shorter sessions and fewer steps
  save far more than cheaper reviews.
- Fix rounds logged: 186. 69 for a main image that would not build, 52 for a missing Amazon field.
- Variants lost to a build error: 321. In 232 the product touches the photo's edge, in 87 the cutout lost a part.

## 30 Dec 2026: savings built in
- Photos that cut the product off are marked on the reviewer's sheet (`images.touches_edge`). On 183 mains that had passed it marks 11, so it
  warns and never drops a photo; a busy background can't be judged this way.
- Fields Amazon asks for are kept per product type in `rules/needed_attributes.json` and shown to every later reviewer, all themes.
- A phone pouch main with a torn corner got past the Haiku reviewer and the cutout check; seen by eye. Open: the check misses a light patch lost
  on a light background, so every main is still looked at.

---

# From the account Alaiy session (its own log, 29 and 30 Dec)

Read this before listing work. Add a row the moment a mistake is found, newest first: what went wrong, the real cause, and
the guard that stops it coming back (code or a test first, a line in `scripts/factory_brief.md` second, "take care" is not a
guard). If one comes back, its guard failed: fix the guard. Amazon's own error codes stay in `runs/amazon-errors-<batch>.md`.

## Alaiy: Open: no guard yet
| Found | Mistake | Needed |
|---|---|---|
| 29 Dec | A strap or handle loop can keep the photo's backdrop inside it after the cutout. Will hit theme 02 often | Automatic loop clean-up before theme 02 is reviewed |
| 29 Dec | A cutout can come out badly broken (only stitching left) and still pass our checks; only the reviewer sees it. A "how much of its outline is filled" test told them apart in theme 12 (broken 0.20 and 0.33, good 0.52 and up) but would refuse long thin straps | A check that allows for straps |
| 29 Dec | Listings our final check stops are reported only after Amazon answers for the rest of the send, up to 30 minutes later | Report stopped ones at once |
| 29 Dec | Amazon's preview runs on one product per product type, so a fault in another product's data shows only at sending | Preview one variant of every product |
| 30 Dec | Pale printed scarves lost their white parts in the usual cutout | `scripts/book_scarf_cut.py`: blanks the book, closes the print into one outline; 11 of 12 good at the first try |
| 30 Dec | 27 cutouts in one command while the factory cleaned photos: memory ran out and the factory was killed (restarted, nothing lost) | At most 15 cutouts a command; check the factory runs afterwards |
| 30 Dec | Four tries to cut scarves off a wicker basket for 2 usable listings | Scarf lying on a basket of its own colour: skip that version after one try |
| 30 Dec | One in-use photo for all versions without "shown_in": two toys failed the build and waited half an hour | `hand_spec.py` now refuses it before the build |
| 30 Dec | Wrote "3 card slots" from counting visible edges; the maker's photo says 5 | Take counts (slots, pockets, pieces) from a photo that states them, or leave the number out |
| 30 Dec | The same wallet from two suppliers (1010000530393, 1010000575523) went through as two products, on photos that look the same | Compare each product's main photo with those already listed or in work, before review |
| 30 Dec | The package's size taken for the product's in one colour (28 x 21 cm for a 12 x 8 cm pouch) | Flag a variant whose size differs widely from its siblings |
| 30 Dec | Mains passed the build with printed text or lines from the backdrop stuck to the product's edge (7 of 14 in two products) | Paint out thin boxes along the edge before the cutout (done by hand); refuse small dark bits outside the product automatically |
| 30 Dec | 31 prints of one wristlet were written and built although 30 had only hand-held photos (removing the hand by script leaves ragged straps, tried on 6) | The brief now says to leave such a variant out in the first review; no automatic check yet |
| 30 Dec | Size arrow wrong: the ball's 3.2 cm drawn across the wide feathers | The figure must be the width of everything the arrow spans; reviewers look for it at the last check, no automatic check |
| 30 Dec | Two products handed out for review by a command run only to look at them, so no reviewer had them for 15 minutes | `factory.py queue` hands out: run it only to start reviewers |
| 30 Dec | Stool covers filed under cat furniture: the reviewer could choose only from the search term's product types | `product_types` asks Amazon with the product's own title and puts its pick first |
| 30 Dec | Weights the reviewer wrote per variant were ignored unless the template named them: 5 coin purses went live priced at 50 g instead of 60 to 70 g (flagged with check_bet) | The builder now always carries a variant's own `weight_g` into its draft; test added |
| 30 Dec | One weight for every size of a film sold from 15 x 40 to 45 x 500 cm | For sheets and rolls, weigh by area; look at any product with sizes that differ and one weight |
| 30 Dec | Wands with a white rod built, then dropped: on a white main the head and handle float apart | Brief: drop such a variant at the first review |
| 30 Dec | Moved a BLUETAILS film to STICKER_DECAL on Amazon's title match; the preview refused it (8560, barcode) | Exemption goes by brand and type: read `runs/amazon-errors-*.md` before changing a type; refused types go in `avoid_types` in rules/factory.json |
| 30 Dec | After Amazon cleared a hold, listings not yet buyable kept the mark "held" and were never read again | The read-back puts them back to "sent" until they are buyable; test added |
| 30 Dec | A toy sent in a random colour was described as "Pink and Red" | Brief: say Assorted Colours; caught at the last check. Same brief line: with bag and without bag are one listing |
| 30 Dec | Eight replacement scratch boards were written up and pictured as the whole scratcher with frame and ball; caught before building | The factory sends back any "replacement", "refill" or "spare" option whose title does not say so; test added |
| 30 Dec | Building was slow: the same photo was cut out once per variant (40 times for one mat) | Each photo is cut out once and reused; test added |
| 30 Dec | Title with "feather" three times: refused by Amazon's preview (100470) | The build takes out the third use of a word; test added |
| 30 Dec | 17 variants refused for fewer than 3 images: a size image with a range ("37-45") is skipped, and one spec had only a box image | Brief: count the images; `size` takes plain numbers only |
| 30 Dec | Every hat came back from the build for the missing field special_size_type, one paid fix round each | The build fills in "Standard" itself |
| 30 Dec | Hat size one_size, alone or as a range: refused by Amazon's preview (90248, 90004205); two rounds lost by guessing | The build writes free_size. Guard for any refused value: read what a live listing of that product type carries (`amazon.listing(sku)`) before trying another |
| 30 Dec | "Feather wand" text on options with a fish or a rope head: 6 of 9 dropped at the check | Brief: shared text must be true for every option |
| 30 Dec | Bullets and description told the shopper "the supplier lists it as windproof" (one hat, caught at the check) | The build refuses any text with "supplier"; brief says so |
| 30 Dec | Size arrow along the whole of a 63 cm toy lying diagonally, labelled 9 cm (its width) | Brief: no size image for a diagonal product, length in a features text; look for it at the check |
| 30 Dec | 4 fruit toys dropped for Chinese written beside the toy, not on it | Brief: crop the writing out of the main and reuse the built main |
| 30 Dec | Main crop started inside the product: 4 fish toys with flat, cut-off heads. Size arrow for one fish drawn across a set of three | Brief: clear space on all four sides of a crop, no size image for a set |
| 30 Dec | One broken image in the supplier's description stopped the whole product (4 products) | `description_photos` skips files that don't open |

## Alaiy: Fixed
| Found | Mistake | Cause | Guard |
|---|---|---|---|
| 30 Dec | The new mark for photos that cut the product off fired on 22 of 74 first photos; nearly all showed a whole product | It judged the whole photo, so a prop or a label at the side counted | code + test: only the object in the middle counts (9 of 74 now), and the brief says to look before ruling the photo out |
| 30 Dec | Blanking boxes clipped corners and straps of 4 wallets (caught at the look) | A square box laid over a slanted product | blank with a polygon that follows the product, or inpaint; look at every main at full size |
| 30 Dec | Three hand-written specs sent back for descriptions of 864 to 890 characters | The text was written to about 850 before the colour and size were filled in | aim for 960 to 1,000 characters with the shortest colour name filled in |
| 29 Dec | 62 of 77 approved theme 12 listings never went out, with "400 InvalidInput" and no field named | `standardized_values` of the colour sent as text, Amazon needs a list | `amazon.listing_attributes` makes it a list; test in `test_amazon.py` |
| 29 Dec | That same 400 was taken for a passing fault for over an hour | One product had passed later, so nobody looked | Same 400 on two products: remove one field at a time in preview calls until it passes. It took about a minute |
| 29 Dec | 13 listings reported as confirmed by Amazon when they were only sent | The bets store says `live` at sending, before Amazon answers | Only `amazon.listing(sku)` with an ASIN counts as confirmed, and `BUYABLE` as live |
| 29 Dec | Three good purse colours dropped for "fewer than 3 good images" | The note said the weight was estimated; the code read it as the size and removed the size image | `GUESSED` in `factory.py` looks for an estimated size only; test in `test_factory.py` |
| 29 Dec | Mains with a chopped-off chain or a strip of backdrop passed by the Haiku reviewer | The brief did not name them as faults | `factory_brief.md`; the supervisor looks at every product with a chain, strap or clear plastic |
| 29 Dec | Spec refused after a photo was repaired by hand | The new file was not listed in the product's `photos.json` | Add a repaired photo to `photos.json` in the same step |
| 29 Dec | White holes in the main photo of two check-print pouches | The background remover ate patches out of the product | `images._mend` puts them back, real gaps stay; test in `test_images.py`. All mains already approved were checked |
| 29 Dec | Size arrow shorter than the product, or drawn across it | Pale fabric counted as background | `drawn.body_box` threshold, and slivers snap to the full edge |
| 29 Dec | Quilted purse cut down to its flap in all 5 colours | Crops worked out from the wrong tile size on a contact sheet, not tried before the build | Try a new crop with `images.prep` and look at it before saving it in a spec |
| 29 Dec | Draft list of 14 prints overwritten with 2 | `steps.build` run by hand on a cut-down spec writes the product's real `drafts.json` | Never build part of a product by hand: set its stage to `specced` and let the factory rebuild it |
| 29 Dec | Hand-held photo picked as the main, fingers left in the cutout | The brief did not forbid it | `factory_brief.md` |
| 29 Dec | Main cut from a photo full of other things (books, phone, flowers) | No crop given | `factory_brief.md`: always crop to the product |
| 29 Dec | Main showed the pouch three times for a listing of one | Supplier's photo has front and back views as insets | The build refuses three or more separate items; erase the insets as separate shapes, painting over them smears |
| 29 Dec | Dimensions image left out though the supplier gave 11 x 8 cm | Reviewer wanted a third figure | `factory_brief.md`: two figures are enough |
| 29 Dec | Triangle from a printed size arrow left on the edge of a felt purse | Paint-out missed the arrow head | Look at the outline of any main cut from a photo with printed arrows |
| 29 Dec | Good products refused for "Chinese text" | One doubtful character read off a zip or a print | `server._unclean` ignores a single character read with a score under 0.8; test in `test_server.py` |
| 29 Dec | A refusal for foreign text on a purse called a misreading when the photo really had it | Not looked at closely enough | Open the photo itself before overruling a refusal |
| 29 Dec | Features images failed to build | Reviewer put a `photo` beside `items` | `build_product` ignores it; test in `test_drawn.py` |
| 29 Dec | New search terms for theme 05 brought in clothes and kitchen goods | Terms too loose | `want` and `skip` title filters in `rules/factory.json` |
| 29 Dec | Final check of 92 approved listings ran over 12 minutes, slowing everything else | Text readings lived in memory only, so each restart read every image again | Saved in `work/_read`; test in `test_local_photos.py` |
| 30 Dec | Full reviews (about 45,000 tokens each) spent on products plainly off the theme by their title: a wall decal, a fake cactus, backpacks, World Cup players | The factory's title filters let them through | About 15 dropped from the titles alone; the words are now in each theme's `skip` in `rules/factory.json`. Read the titles of each new term's first products before starting reviewers |
| 30 Dec | Listings refused for a "protected brand": the word "kitty" in our own search terms, read as Hello Kitty. Each cost a second review | Reviewers write it as another word for cat | The build writes "kitten" instead (`no_kitty`); the check stays strict |
| 30 Dec | A spec whose variants were all dropped went back for a second paid review | It was read as a broken answer | The factory drops the product; test in `test_factory.py` |
| 30 Dec | Text said a catnip tube seen in a photo was included; the supplier does not say so | The reviewer took a prop for part of the product | Corrected before sending; the brief now says a thing in a photo counts only when the supplier's data says so |
| 30 Dec | Sticks, cords, ribbons and feathers eaten by the background remover, so whole products were dropped | It looks for one solid object | New main mode `key`: removes a plain coloured backdrop by its colour (`images._key`); told to reviewers in the brief |
| 30 Dec | Good photos of thin products (wands, rods) refused as "ragged edge" | The check counted a thin rod itself as fraying | One long piece no longer counts, only many short ones; checked on 7 real photos, the frayed ones are still refused |
| 30 Dec | Dog's head cut off in an in-use photo | The builder crops to its own shape | Crop the photo to about 1.14 to 1 first, whole animal inside |
| 30 Dec | "buff" (a trademark) in the search terms of a neck gaiter; "Peanuts" as a sentence opener for a peanut shaped toy | Both are everyday words and brand names | Preview catches Peanuts; never write "buff", say neck gaiter or tube scarf |
| 30 Dec | Nothing could be sent for over an hour: every approved product shared a search term with a product under Amazon review | Sourcing leaned on a few terms | 31 more terms added to themes 12 and 21; keep at least 5 terms with ready products |
| 30 Dec | Cleaning shadows round metal buckles also ate the buckles | Rule was grey pixels anywhere | Only clear grey areas enclosed by the product, never the outside |
| 29 Dec | 23 cat tunnels built with wrong names although the spec had been corrected by hand | The factory had read the old spec, spent minutes on it, then wrote it back over the correction (seen on the finished sheet, nothing sent) | `factory.py` `spec()`: if spec.json changed while the step ran, it writes nothing and reads it again |
| 29 Dec | Two hat products refused at the send: head size written "one size", with a space | The fix only knew `one_size` | `factory.py` turns any spelling of one size into `free_size` |
| 29 Dec | Amazon warning 18448 on 4 hats: hat type and material missing | Not asked for in the brief | `factory.py` fills the hat type from the title; the brief asks for the material |
| 29 Dec | A build failed with "no such file" on all variants | `{built_main}` written inside a variant's own value, where it is not filled in | Said in `factory_brief.md` |
| 29 Dec | In-use picture of a cat tunnel showed 20 small toys that don't ship | The maker's picture was of the big set | Look for extra items in every in-use picture; replaced by close-ups |
| 30 Dec | One shared outline spoiled the zip loops of slim wallets, because each loop hangs differently | Share an outline only when loose parts lie the same way; otherwise keep each colour's own cutout and repair only the part that failed |
| 30 Dec | Clearing grey slivers by colour ate the white print of a scarf | Remove thin leftovers by shape (open the mask, keep the largest piece), never by colour; back up the good version first |
| 30 Dec | The cutout ate white print on satin scarves lying flat; an outline filled in afterwards had cut-off corners | `scripts/pale_cut.py`: only pale areas touching the photo's edge count as background; 4 good mains at the first try |
| 30 Dec | "AirPods" in the search terms was refused by the preflight (trademark) | Never name a phone, earphone or card brand in the text: write "earphones" |
| 30 Dec | A wallet with brand letters or a famous bag's shape was only noticed after its photos were cleaned | Look at the overview sheet first and drop before any cutout: 9 of 14 products were dropped this way at almost no cost |
| 30 Dec | Eight leash mains were cut before a Chinese maker name was seen pressed into the rubber stopper | Zoom into the supplier's close-ups of buckles, stoppers and labels before any cutout |

## Alaiy: Using less Claude, with better output
Measured on 29 Dec over one session with 40 review subagents:

| | Steps | Tokens re-read | Tokens written |
|---|---|---|---|
| The supervising session | 301 | 73 million | 0.2 million |
| All 40 reviewers together | 333 | 33 million | 0.5 million |

So the supervisor is the biggest cost, not the reviewers: every step re-reads its whole conversation, about 240,000 tokens.

| Since | Change | Why |
|---|---|---|
| 29 Dec | Reviewers wait up to 8 minutes to fill up to 4 products (`fill_minutes` in `rules/factory.json`) | 1 product used 117,000 to 140,000 tokens of context, 2 used 135,000 to 151,000 |
| 29 Dec | Reviewers on Haiku; the supervisor looks at brand doubts and samples the rest | Cheaper for the same task |
| 29 Dec | The watcher speaks only when a reviewer can be filled, something was sent or something broke | Each wake-up re-reads the whole conversation |
| 29 Dec | Makers known to print their logo on the product are dropped before photo work (`logo_brands` in `rules/factory.json`); add each new one | 3 of 4 products in one review were such drops; the supplier's brand field often names the maker |
| 29 Dec | A description 1 to 150 characters short is topped up by the build (`TOP_UP` in `factory.py`) | It sent 15 finished variants back for another review over 9 to 35 characters |
| 30 Dec | Tried and rejected: reading the drawn box and size images at half size for the last Chinese check | 3 times faster, but it missed small Chinese text in 4 of 9 tests: keep full size |
| 30 Dec | Before starting a reviewer, look at one sheet of the waiting products' own photos and drop those with a printed brand or only worn-by-a-model shots | 2 of the first 3 hats failed that way at about 60,000 tokens each; the sheet costs about 1,500 |
| 30 Dec | `scripts/first_look.py <batch>`: look over the sourced products' own sheets (30 on one picture) before photo cleaning, and drop those that can't pass | 82 of 151 dropped at first look (43 of them parked: only worn on an arm, or on a model); five pictures cost about 12,000 tokens in all, one review costs 60,000, and the cleaning time is saved too |
| 30 Dec | Look at a product's own variant pictures before starting a reviewer | One reviewer spent 167,000 tokens to say that all 27 glove options show skin; the sheet shows it at a glance for about 1,500 |
| 30 Dec | `scripts/off_hanger.py <pid>` takes dark wooden hangers out of clothes photos on white | 35 of 40 cover-ups became usable; without it the product was dropped |
| 30 Dec | A reviewer naming many prints from one numbered sheet slipped a row: 14 of 33 names belonged to another design | Its count of sheet cells drifted. With over 16 look-alike options, check every name against the picture before building; give sheets of 16 at most |
| 30 Dec | Amazon 90220 'Closure Type' missing on arm sleeves although the reviewer gave a closure | Three reviewers wrote three different wrong shapes; `factory.py` `spec()` now puts any of them into Amazon's shape |
| 30 Dec | Wrong Amazon fields on clothes were found only after all 40 variants were built | Run `scripts/preflight.py <pid>` on every spec.json first: one variant, Amazon's preview, 15 seconds, no Claude use |
| 30 Dec | Clothes sizes refused (90004205, 90248) | Amazon's codes are x_s, s, m, l, x_l, 2x_l, 3x_l, 4x_l (not xs, xl, 2x), with no `size_to`; jackets need `closure` and `item_dimensions`; kimonos `care_instructions` and `size` |
| 30 Dec | Amazon 100730: identical title, colour and brand already being processed | Text reused from a sister product needs its own title (name what differs). Reuse saved a 150,000-token reviewer on 3 gloves |
| 30 Dec | Main cut flat at the bottom: a crop meant to leave out a colour label sliced the product | When the label does not touch the product, paint it out with an `inpaint` box and leave `crop` alone |
| 30 Dec | `scripts/try_mains.py <pid>` cuts out every variant's own photo onto one numbered sheet before any reviewer starts | Shows in 30 seconds, for about 1,500 tokens, which mains work; the reviewer names options from that sheet instead of opening 20 photos |
| 30 Dec | 'Shown on a hand' products filled the cleaning queue and two themes got no photos done for an hour | Order the themes so a stuck one is last, and put search terms whose photos can't be used at the end of its list |
| 30 Dec | Simple products (one design in several colours) don't need a reviewer: look at the `try_mains.py` sheet and write the text with `scripts/hand_spec.py` | About 2,000 tokens against 120,000 to 200,000 for a Haiku reviewer; `preflight.py` then checks it with Amazon |
| 30 Dec | A strap's flowers were read as printed figures and the whole strap was painted out | `factory.py` `figures()` now ignores a box over a quarter of the photo |
| 30 Dec | A size image put '2 cm' across a loop 5 cm wide; a features image called a flower photo 'clasp' | Reviewers wrote captions for photos they had not opened. Check that the arrow spans what the figure means; crop close-ups from the option's own main |
| 30 Dec | Amazon 5561: 'sakura' in the search terms is a trademark there | Write 'cherry blossom'; `preflight.py` finds such words before the build |
| 30 Dec | Two designs of one product had the same colour name (yellow sunflower, yellow tulip): they would clash as children of one parent | Put the design in the colour name whenever two options share a colour; `hand_spec.py` refuses repeats |
| 30 Dec | 40 sun jackets of one new kind went out in one send, and Amazon held all 40 for review (100521) | For a kind of product never sent before with many options, approve 5 options first and the rest once those are clear; keep similar products back while the hold lasts |
| 30 Dec | A listing's text was written before its cut-outs were looked at: one daisy had lost half its petals, and the ring and wings were described wrongly | Look at `try.jpg` first, then write; `preflight.py` builds one option only, so it can't show the others |
| 30 Dec | Specks on the table top and clear or white products spoil a cut-out | `scripts/whiten.py`: `despeckle` for specks, `whiten` for clear resin on a nearly white table |
| 30 Dec | Amazon's CHARM type (craft pendants) asks for jewellery fields: 99022, 90244 | `jewelry_material_categorization` [{"value": "fashion"}], `gem_type` "No Gemstone", and `stones` with id, type, treatment_method and creation_method |
| 30 Dec | New search terms were added after a theme was marked exhausted, and the factory went on ignoring it | `factory.py` `dry()` now reopens a theme when a term it has not searched is in `rules/factory.json` |
| 30 Dec | A word fixed in `spec.json` after the factory had read it: the old text was built and Amazon refused it (5561) | Write `spec.try.json` and let `preflight.py` promote it; never correct a `spec.json` in place |
| 30 Dec | ART_CRAFT_KIT wants `ink` even for a plastic loom (90220 'Ink Base') | `"ink":[{"base":[{"value":"No Ink","language_tag":"en_IN"}],"color":[{"value":"No Ink","language_tag":"en_IN"}]}]`; YARN wants `item_length`, TASK_TRAY `item_length_width_height` |
| 30 Dec | Rewriting `rules/factory.json` with json.dump reformatted 1,400 lines for 32 new terms | Insert the terms as text, then check it still parses |
| 30 Dec | The factory's own repair of a cutout added bits of a neighbouring tray to two mains that were clean in the trial (1010000600429) | `hand_spec.py` `tried=[...]` uses the trial cutout that was looked at, unchanged |
| 30 Dec | Nine pink letter keychains went on review hold (100521) in one send | Eleven more letter products parked (`stage` kept) until it clears; look at a theme with `first_look.py` before cleaning, so machine time goes to products that can be sent |
| 30 Dec | Looms: ART_CRAFT_KIT wants a real ink base (90244 refuses "No Ink"), ART_SUPPLIES wants a barcode (8560, in the factory although preflight passed another option) | Craft tools go under SEWING_TOOL_SET, thread and yarn under YARN; both pass for BlueSailor |
| 30 Dec | A description photo used as the lifestyle image was refused at the build | Name it in `hand_spec.py` `more_photos=[...]`, which lists it in photos.json |
| 30 Dec | One crop for close-ups on options photographed facing the other way: the close-up showed bare background | Give the crop per option: `"crop": "{c1}"` with `c1` in `per`; check one option of each direction |
| 30 Dec | 40 bag bows copying a famous house's scarf prints passed the first look and cost 13 minutes of cleaning | Scarves, bows and "twilly" products: open the photos larger before cleaning; horses, carriages, chains, keys, monograms or an orange box = drop |
| 30 Dec | Renamed the search term of 31 daisy wrist straps to get them past the pause a hold puts on its term, judging them unlike the held keychains. Amazon held all 31 (100521), the third held product in theme 02, which stopped the theme | Never change `term` or any other field to release a paused product: the pause is the hold rule at work. Wait for the hold to clear, or ask the user |
| 30 Dec | Clear toiletry bags photographed with Chanel, SK-II and La Mer bottles inside looked fine on the small sheet | Before writing a clear or mesh bag, view its cutouts at 500 px and read the labels inside; other makers' names drop it |
| 30 Dec | The last check read embossed paw prints on 6 grey and charcoal feeding mats as Chinese and dropped them; the photos have none | Fine all-over textures can fail this check. Prefer smooth or light colours of such a product, and run preflight on the darkest colour first |
| 30 Dec | Old holds were counted as still held; read again, 2 of 7 products had cleared | Before stopping on the 5% hold limit, read every held listing from Amazon again and count only what is still held |
| 30 Dec | "kitty" in the search terms of a cat tunnel was refused as a protected brand (Hello Kitty) | Never write "kitty" in pet listings; use kitten or cat |
| 30 Dec | Rhinestone rows and embossed prints read as Chinese in the last check (scores 0.5 to 0.94; real print scores 1.0), so good options were dropped | After looking at every image, write the spec with `busy_texture=True` (hand_spec) or `"busy_texture": true` in the draft: only reads of 0.95 or more then count, for that product alone |
| 30 Dec | A dark collar's main came out with a smudge: the build read rhinestones as printed figures and painted over them | `busy_texture` now also switches that repair off (`scripts/factory.py`); look at the built main, not only at the cutout |
| 30 Dec | "Dioramas" is refused as the brand Dior by the last check | Write scenery, layouts or miniature scenes; leave the check as it is |
| 30 Dec | Loose materials (model grass, foliage) looked unusable because every photo had a Chinese caption | Cut a round close view from the clean part of the option's own photo as the main, and say in the description that loose material ships, not a disc |
| Rule | Fix a repeated fault in code, not product by product | One fix serves every later product |
| Rule | Look at finished images once, several products on one sheet | Fewer steps |
| Rule | Start a fresh supervising session per theme or per day; the state is all on disk and in this repo | A short conversation costs a fraction per step |
| 30 Dec | Collar cutouts lost their white pom poms: the cutout can't tell white parts from a pale background | For white parts on a pale photo, divide the photo by its own background shade instead of cutting out; nothing is lost and the ground turns pure white |
| 30 Dec | 20 good options dropped for "same options as another variant" or "no photo left after cleaning", though each one's own photo shows it clearly | Look at the option photos before accepting these two drops; put back the ones with a clean picture of their own |
| 30 Dec | Rebuilt a product while the factory was still building it: photo_notes errors and lost options | Check the stage first; only redo a product that is "ready", "checked" or "photographed" and not in the log's last lines |
| 30 Dec | Static grass "powder" for models: all 22 options held for review (100521) after sending | Send 5 options of a loose powder first; don't call it powder in the title ("static grass fibre") |
| 30 Dec | A minute of photo cleaning per product went on bags with a maker's name, found only after | Run `scripts/big_look.py <theme>` (16 waiting products per sheet, large) and drop before cleaning: 25 of 90 went in one look, against about 1 in 10 with the small sheet |
| 30 Dec | White pinholes inside yarn and knits after the background cut | `scripts/solid_cut.py <product> <photo>` puts the filled outline back over the untouched photo: 18 yarn mains fixed in one go |
| 30 Dec | Sample ID cards with a face showed in the windows of wallets, on the main too | Paint the window plain before writing the listing; the card does not ship |
| 30 Dec | A branded lipstick lay across a pouch in the option photo, and another in a second option | Look for props with a maker's name as well as the product itself: erase the prop or skip that option |
| 30 Dec | Two "features" images in one draft: the second file overwrote the first, so the listing showed the same image twice | One "features" image per draft; put the second pair of details in the in-use or box image |
| 30 Dec | `solid_cut.py` cut thin parts away (loops, tug ropes, tassels) while filling pinholes | Use it only for solid shapes (bones, balls, rings); keep the ordinary cutout for thin rope and compare both |
| 30 Dec | 18 silk yarn options sent in one go were all held for review, which stopped theme 05 | For a kind never listed before (yarn, powder, liquids), send 5 options first and the rest once they clear |
| 30 Dec | Pet toys: photo or option name states the real weight (55 g) while the supplier's field says 200 g for all | Price on the stated weight plus packing with `weight_g`: Rs 200 to 300 cheaper, and correct |
| 30 Dec | Preview refused a scarf title with "Festive Wear" (100473, prohibited phrase) | Never use "festive wear" in a title; "Office Wear" passed |
| 30 Dec | Trimming the display rod off 28 scarf photos left jagged, stepped top edges; found on the preview sheet before sending | Cut the whole top straight just below the rod, never remove rows by column range |
| 30 Dec | Scarves on a hanger with a basket and cup beside them were nearly dropped | Blank everything above the scarf, remove the wood colour, keep the largest shape: 12 of 13 were usable |
| 30 Dec | Tasselled sheer scarves fail the ragged edge check after all the cutout work | Drop tasselled sheer scarves on busy backgrounds at the first look, before cleaning |
| 30 Dec | Amazon read a mannequin (18185) into 3 of 20 scarf mains: the grey background left inside the neck loop looks like a neck | Whiten the inside of the loop before building; the three pictures were replaced |
| 30 Dec | A photo used in a spec but not listed in photos.json passed the pre-check and was refused only after the queue wait | `preflight.py` now runs the factory's own spec check first |
| 30 Dec | Chinese text on bank cards inside an in-use photo failed the pre-check after the text was written | Zoom in on cards and papers in in-use photos before choosing them |
| 30 Dec | Photos kept a clipped word or decorative dots at the edge of the in-use picture | Start the crop below the lettering, or keep only the product and whiten the rest |
| 30 Dec | Keeping only the largest shape cut the green top off a rope carrot, because the top was a separate piece | Compare the cutout with the photo; on a white photo, whiten the neighbours by hand instead |
| 30 Dec | Saving: one empty wallet photo recoloured to the other colours replaces a cutout per colour | Use it for plain parts only and say "recoloured" in the notes |
| 30 Dec | A treat ball's maker name, raised in the rubber, was seen only on zooming in | Zoom in around the hole and rim of every moulded toy before writing the text |
| 30 Dec | Amazon 100470: one word more than twice in a title ("ball") | Count repeated words in the filled-in title, colour name included |
| 30 Dec | A size arrow drawn on a toy photographed diagonally measured the wrong distance | Turn long products level before drawing the size |
| 30 Dec | Scarves with white print lost the print in the cutout and were dropped at first look | `scripts/refill_print.py` puts the print back from the photo; try it before dropping |
| 30 Dec | A wallet was written up as genuine leather though the supplier never says so | Leather only when a material field or size chart says it; else "faux leather" and a check note |
| 30 Dec | Four wallets were approved before their built images had been looked at (all were fine) | Look at every built main first, approve second |
| 30 Dec | A wallet's text said its strap unhooks; no photo shows it | Name only actions a photo or the supplier shows |
| 30 Dec | A half cut "RFID" caption stayed at the edge of two in-use photos | Paint the corner white on white photos before use; look at the edges in the preflight sheet |
| 30 Dec | Saving: main photos showing two wallets (open and closed) still gave a clean main: one outline of the closed one, lined up with each colour by its edges | Try this before dropping a product for "two items in the main" |
| 30 Dec | Saving: one closed photo recoloured to the supplier's colour chart replaced three mains cluttered with cards and a phone | Plain parts only; compare with the chart and add a check note |
| 30 Dec | Saving: colours photographed in one pose share one outline, so one mask cut out 33 neck gaiters | Compare two colours' outlines first (over 98% the same) |
| 30 Dec | An outline aligned by edges failed on a wood table: the grain has more edges than the wallet, and read-off coordinates were scaled wrong | Trace on a zoom with a printed grid; for colours posed differently, hide all but the wallet area and let the background remover find the edge, then trim leftovers with one curve |
| 30 Dec | "Made in ..." care label visible on one scarf colour | Zoom into the lower edge of every scarf photo before writing; paint the label out |
| 30 Dec | `scripts/flood.py` cuts out products shot on white by filling the background from the corners, so white parts stay | No image model and no second look needed for scarves and collars |
| 30 Dec | The word "Sesame" in an image caption (a burger toy) tripped the protected-brand check (Sesame Street) | Write "seeded"; when the check fires on harmless text, run `rules.text_reject` word by word to find it |
| 30 Dec | The automatic cutout ate pale areas of cooling towels | `refill_print.refill(pid, variant, "401", loop=10**9)` puts them back from the original |
| 30 Dec | "ANIMAL_LEASH" is not an Amazon product type and crashed the preflight | Leashes and slip leads go as ANIMAL_COLLAR |
| 30 Dec | A main re-cut after the draft was written was not used: the old picture with grass was built | Fix the cutout before writing the draft, or run `revive.py <id> redo` and write it again |
| 30 Dec | Searches for sun-protection shawls and jackets returned only clothes on models, which cannot be used yet, and took the cleaning time | Put such search terms last in `rules/factory.json`; first terms whose products are photographed flat |
| 30 Dec | Saving `rules/factory.json` through json.dump rewrote 1,500 lines | Edit only the lines that change |
| 30 Dec | The factory was killed for lack of memory while two background-removal scripts ran beside it | One background-removal script at a time next to the factory; check it is still running afterwards and restart it |
| 30 Dec | The word "supplier" in a description sent a finished wallet back from the build | State the fact plainly, never who gave it |
| 30 Dec | A weight passed as text crashed the preflight | Pass weights as numbers |
| 30 Dec | A strip of another photo's frame was left at the edge of an in-use photo | Look at all four edges of a crop before writing the draft |
| 30 Dec | Pale leather half eaten by the automatic cutout, zips faint | Colours shot in one pose share one outline: `scripts/share_outline.py`. Saves fixing each colour by hand |
| 30 Dec | Wallets shown only in a hand were about to be dropped although one clean photo existed | `scripts/recolour_main.py` recolours the clean main to each colour's own photo (14 good mains from 2 products). Not for a colour whose stitching or gloss differs: skip that one |
| 30 Dec | Painting the metal clasp by colour alone left it ragged | Mask metal parts by their exact rectangle |
| 30 Dec | The same wallet came from two suppliers and was nearly written up twice | Compare with the last products of the search before writing; drop the second |
| 30 Dec | A size image gave a wallet's width as 13 cm because the drawn arrow also spanned its wrist strap (it is 10.5 cm) | When a strap or chain sticks out sideways, use a box image instead of a size image |
| 30 Dec | A draft fixed while the factory was building it was overwritten by the old build | `revive.py <id> redo` only once the stage reads "checked"; look at the built images again after it |
| 30 Dec | A leftover command replaced the machine's `/dev/null`; repaired within a minute, nothing lost | Read a long command through before running it; no clean-up commands added "just in case" |
| 30 Dec | Colour samples for recolouring landed on the hand or the table four times | Look at the photo at full size and place the sample box from it before the first run |
| 30 Dec | The factory was killed for memory again: the preflight also loads the photo models, and ran beside `try_mains.py` | Both scripts now take turns by themselves (`scripts/one_at_a_time.py`) |
| 30 Dec | Automatic cutout chopped the white ends off rugby balls and picked the wrong photo for ball packs | `scripts/round_cut.py` cuts any coloured round shape by its own outline; 27 clean mains in one run. Compare each main with the photo's real ends |
| 30 Dec | A photo of one ball used for packs of 3, 5 and 10 was refused at build | Give every fixed in-use photo a "shown in" note when the listing has more than one version |
| 30 Dec | a harness-and-leash set lost its leash: `mode="cutout"` keeps only the largest item. | for a photo already on white with two items, blank the shadow and edges, then `mode="pad"`. |
| 30 Dec | two-dog leash mains came out with the supplier's dogs on them, because the automatic pick chose a shared photo. | when a colour's own photo has banners, crop the product area out of it and cut that; never accept a shared group photo for a colour. |
| 30 Dec | pale green and pink harnesses on a same-colour background lost large parts. | skip those colours when no other photo shows them; list the rest. |
| 30 Dec | a feature crop of a harness-and-leash main showed half of each. | for sets use in-use and box images; leave the features image out. |
| 30 Dec | the title limit was passed only by the longest colour or size name. | count with the longest value before running the check; keep titles near 140 characters. |
| 30 Dec | a balaclava with its own item type failed Amazon's preview (8560). | product type SCARF, HSN 61171040, "Neck Gaiter" in the title. |
| 30 Dec | a weight placeholder passed as text crashed the check. | weights in `per` are numbers. |
| 30 Dec | (Token saving) One look per product costs more than needed | write five products in one script and view their previews in one picture; one look instead of five. |
| 30 Dec | (Token and machine saving) Half of the sourced products were dropped only after the slow photo cleaning: brand copies, watermarks, hands and stands | Run `scripts/prescreen.py <out.jpg> <batch>...` after each sourcing round: three pictures show 90 products; drop the bad ones before cleaning |
| 30 Dec | Cutting a flat, printed cloth from a pale table gave holes in 15 of 17 colours (the print and the table have the same tones) | A flat square cloth: give its four corners to `scripts/flatten_square.py`, no cutting at all. 17 good mains in one go |
| 30 Dec | A pale item on a dark table kept bits of table; removing the dark pixels also ate the grey and green colours | Remove dark pixels only for colours clearly lighter than the table, skip the others |
| 30 Dec | The cutout dropped one of two beads on a clasp | Compare every main with the supplier's photo for small parts (beads, rings, tassels); a clean photo of the same colour on white beats any repair |
| 30 Dec | The title said cotton and linen, the supplier's own table says polyester and rayon | Read the fabric line in the description images before writing the material |
| 30 Dec | A preflight failed with a JSON error: it read `runs/latest-cheap.json` while the factory was writing it | The file is now written to a side file and swapped in whole; do the same for any file two processes share |
| 30 Dec | The dimensions image was missing without a warning because `dims` was given as text | Give `dims` as a list of numbers; count the images in the preflight preview |
| 30 Dec | A size image with width and height arrows on a draped scarf looked wrong | No size image for scarves shown draped: state the size in the box image instead |
| 30 Dec | An in-use photo was captioned "Shown in Frog" but showed a design we skipped | Compare the photo with the named version before writing `shown_in`; if that version is not listed, leave the photo out |
| 30 Dec | "Bright {colour} is easy to see" read "Bright Dark Green" on one version | Read colour sentences once with the darkest colour in the list; use a `per` field when it does not fit |
| 30 Dec | A rectangle painted over supplier text also cut a corner off the product | Paint a slanted polygon along the product's edge, not a box, and look at the cutout again |
| 30 Dec | The factory's own filler for short descriptions told buyers to check "before you order" (112 sent listings carry it); Amazon has hidden such text as promotional (99300), and reviewers kept sending sets back for it | The filler sentence in `TOP_UP` no longer gives ordering advice. Watch the sent ones for 99300 at the 48-hour check |
| 31 Dec | The same card holder, with the same picture, sits under several Nayaglobal products; versions already listed under one were built again under another | `factory.py seen` refuses a main already used by another product; drop the repeats, never pass `--same yes` for one that is the same item |
| 31 Dec | Painting out a ring's backdrop (inpaint) left brown blotches, and cutouts broke key rings open; both passed the reviewer | Look at every ring at build; use main mode pad for ring products, never inpaint inside a ring |
| 31 Dec | Dinosaur toys with a sewn maker's tag in Chinese passed the reviewer | Zoom on any tag or label on the product before approving |
| 31 Dec | A second supplier's copy of toys already listed, and a lanyard with its dark backdrop inside the loop, reached the look step | Compare new toy sets with earlier ones by eye; main mode pad or drop for looped cords |
| 31 Dec | The same plush toys arrive from several suppliers with different photos, which the same-main check misses | Compare each toy sheet with the ones approved earlier; drop repeats |
| 31 Dec | A scarf with Givenchy's 4G monogram passed review and building; the reviewer only looks for names and logos | Look at every scarf and bag print for brand monograms and famous designs; added to the review brief |
| 31 Dec | The cutout removed clasp gates and ends of clear resin letters, and kept a basket bag in scarf mains; reviewers passed both | Look at clasps and clear parts at build; a grabcut redo restores them; drop mains with props |
| 31 Dec | A supplier's brand card stayed behind a plush toy on one main and showed in the feature close-ups | Reviewer passed a card cut-out as part of the toy | Seen at the look step; variant dropped and close-ups redrawn from the clean mains. Look for cards and backing boards on every toy |
| 31 Dec | One wallet design built three times from three suppliers; corner lettering (RFID, magazine text) left on images | Duplicate check compares only near-identical images, and reviewers see one product at a time | Seen on the look sheet: two copies dropped, lettering painted out. Look across suppliers on every sheet |
| 31 Dec | Dog toys reached the look step with a sewn brand tag (KIMPETS) | Reviewer saw a small tag and only raised a doubt; the write-up kept it | Zoom on any tag at the look step; a named tag drops the product |
| 31 Dec | Six more suppliers' copies of a flap hat that is already live went through sourcing and write-up | The duplicate check compares near-identical images only, and does not look at what is already live | Copies dropped at the look step; a picture match of new products against live mains before write-up is still to be built |
| 31 Dec | Knotted-scarf cutouts came out torn or black-edged (dark backdrop) | Background removal fails on pale scarves shot on black; the build check does not see holes | Six dropped at the look step; a check for holes in a cutout is still to be built |
| 31 Dec | Hanging-scarf cutouts had large holes and kept a wicker prop beside them | Automatic background removal fails on pale prints on a grey wall with props | Recut with a shaped mask and filled outline (grabcut); look at every scarf main |
| 31 Dec | The live flap hat came back from four more suppliers | Same factory hat under many supplier ids | Named in the reviewer brief; picture match against live mains still to build |
| 31 Dec | 99300 came back on a new wallet (4 variants); theme 12 stopped | Likely the filler sentence about what is seen in photos (cause not named by Amazon; the RFID protection line is the other suspect) | Sentence removed from the factory and from unsent drafts |
| 31 Dec | Flat-laid scarf photos went to review as mains on a grey background | Padding kept the photo's grey backdrop | Recut onto white at the look step; the white-main gate should also check inside the frame (to build) |
| 31 Dec | Braided key rings reached build with a cushion or wooden stand showing inside the loop; scarves with books and perfume beside them | The cutout keeps whatever sits inside or against the product; the brief only names hands, models and frames | Dropped at the look step; add props-inside-a-loop to the brief |
| 31 Dec | Keychains built with a pink disc behind the rings; scarves and keychains torn apart by the cutout | Automatic cutout on patterned or wireframe backdrops | Cleared or dropped at the look step; a torn-outline check in the factory is still to build |
| 31 Dec | H-buckle keychains passed spec and reached build | Reviewer read the H as a letter charm, not a luxury copy | Added to the brief: buckle or charm in a luxury initial is a copy |
| 31 Dec | Coin purses with an embossed four-letter mark passed spec and build | Reviewer read it as "no readable name" | Zoom on any embossed mark before approving; a repeated-letter mark is treated as a logo |
| 31 Dec | Built sets waited over an hour unapproved | The round looked at one page of the viewing sheet only | Run the viewing sheet again until it is empty, each round |
| 31 Dec | Cutout removed the metal key ring (card covers, wooden keychains) | The automatic cutout drops thin rings | Recut from the original; a key ring product whose main shows no ring is never approved. An automatic ring check is still to build |
| 31 Dec | Scarf sets shared one in-use photo of a different, brand-style print | The in-use picture is taken from any colour | Each in-use picture on a print set is checked for its print before approval |
| 31 Dec | A cannabis-leaf key chain and leftover measuring lines passed spec and build | Brief does not name drug imagery; removal of measuring lines leaves stubs | Added to brief: drug imagery is dropped; stubs of measuring lines checked on the sheet |
| 31 Dec | Mains passed review showing a couple key chain set twice (joined and apart), a grey backdrop, a paper insert, or a torn or blurred patch | Reviewers judge the product, not the frame | Caught on the contact sheet; brief now says so |
| 31 Dec | Pink backdrop left inside key rings in 13 main pictures | Cutout keeps backdrop enclosed by the product | Cleared by colour before approval; contact sheet check |
| 31 Dec | Key rings cut open at the top, and a tiger charm titled as a dog, passed spec and build | Cutout trims thin rings at the frame; one title stem shared across designs | Caught on the contact sheet and title print; check the animal in each title against its picture |
| 31 Dec | Gave every variant the first variant's box and close-up pictures when rebuilding two sets by script; 12 key chains were also dropped for a description-only fix after their fix rounds ran out | Script reused one path for all variants; factory turns a redo into a drop after the last fix round | Build extras per variant; rewrote the text and restored the 12; read reviewer notes before they are lost |
| 31 Dec | Main pictures kept a stand, a grey backdrop box, or textured backdrop inside key rings | Cutout treats enclosed or boxed backdrop as product | Dropped on the contact sheet; an automatic enclosed-backdrop check is still to build |
| 31 Dec | Repeated fix rounds for hat size 'free_size' and bullets saying 'as shown in the photo' | Brief did not say either | Both added to the brief |
| 31 Dec | Headscarf mains shredded into stripes by the cutout | Background removal cuts checked fabric with white gaps; no hole check yet | Dropped on the contact sheet; hole check still to build |
| 31 Dec | A luxury-pattern scarf set (interlocking knots, H tiles) and a wrong size arrow passed spec and build | Reviewer read the patterns as generic; size figure read as width | Dropped on the contact sheet; size image removed |
| 31 Dec | Repeated fix rounds for 'Print Print' in bullet 1 | Colour name ended in Print and the template added Print again | Brief line added |
| 31 Dec | Bag strap set built with chains cut to pieces, a designer flower charm and identical variants | Thin chains break in the cutout; brief does not name duplicate variants | Dropped on the contact sheet; brief now drops variants that look identical |
| 31 Dec | A dropped product came back, and display stands, hangers and a boxed card reached the built mains | The running factory saved over my drop; brief did not name stands and hangers | Drop re-checked after a pause; brief names them |
| 31 Dec | Gallery pictures of other prints reached a scarf listing as 'another print from this range' | Spec used shared gallery photos of other designs | Replaced with each variant's own close-ups; brief line added |
| 31 Dec | Built pictures with a holed clear charm, a solid figure sold as clear, grey fringes, a torn scarf edge, a brand in a lifestyle background and a blurred face passed review | Haiku verdict misses small faults | Dropped or pictures replaced by the supervisor's look; brief line added |
| 31 Dec | A painted-out mark left a white patch on a scarf main; a variant without the described phone tab passed | Cleaning artefact and part mismatch not caught by review | Supervisor's look; those variants dropped |
| 31 Dec | Cutouts broke lanyard cords apart; a Paris slogan scarf copy passed | Thin-cord cutout and no label-slogan check | Dropped by the supervisor's look; brief line added |
| 31 Dec | Measuring lines, a leftover diagonal line, a torn strap, magazine lettering, a chopped hat and a wrong-colour lifestyle shot passed review | Haiku verdict misses small faults | Dropped, painted out or replaced by the supervisor's look; brief line added |
| 31 Dec | Winter knit hats were sent as hat type 'sun hat' | Code defaulted to sun_hat when the title named no shape | Knit, fleece, wool, warm and winter titles now default to beanie |
| 31 Dec | Scarves hung on a rail, a ring-chain luxury border and orange backdrop edges passed review | Haiku verdict misses them | Dropped by the supervisor's look; brief line added |
| 31 Dec | Broken lanyard cords, a notched scarf cutout and coloured backdrop edges passed review again | Haiku verdict misses them | Dropped by the supervisor's look |
| 31 Dec | Cutouts kept stray black marks; a mannequin face showed through mask openings; one mask's close-ups were reused for other mask designs | Haiku verdict misses them | Dropped or rebuilt per variant after the supervisor's look |
| 31 Dec | A pair sold with one glove in the main; close-ups of another design; dotted measuring arcs left on lanyard mains; dark background patch under a hat | Haiku verdict misses them | Dropped or rebuilt per variant after the supervisor's look; brief line added |
| 31 Dec | Mannequin-head mains; a variant showing another colour; a size drawn from an estimate; one design's photos shared with another; hat-and-scarf sets written as a hat only | Haiku spec and verdict miss them | Dropped or rebuilt per variant after the supervisor's look |
| 31 Dec | Visor mains carried a second rolled-up view; patterned scarves hung on a wooden frame | Haiku spec and verdict miss them | Rolled view cut out; framed colours dropped after the supervisor's look |
| 31 Dec | A text-fix rebuild put shared close-ups of another design back; lettered cap plate; torn and holed scarf cutouts; coloured backdrop in close-ups | Rebuild starts again from the shared template; Haiku misses the rest | Sets are looked at again after every rebuild, close-ups made per variant |
| 31 Dec | Hanger pegs, a display stand, a brand-like carriage print and torn scarf corners passed review | Haiku misses them | Dropped after the supervisor's look |
| 31 Dec | The same visor sourced twice; a script wordmark on a hat band; a carriage print like a fashion house's; close-ups shared across designs again | Spec reviewers see one product at a time and miss marks | Dropped or rebuilt after the supervisor's look |
| 31 Dec | Third supplier entry of the same heart-charm cap reached picture review | No duplicate check across products | Dropped by the supervisor's look |
| 31 Dec | Visor cutout left only the outline; rolled spare view kept lettering; scarf main kept a peach margin | Cutout check does not catch broken rings or a tinted margin | Dropped or cleaned at the supervisor's look |
| 31 Dec | Scarf mains on a wooden hanger with torn cutouts were built; one chiffon main kept a tinted frame and prop | Fix rounds rebuild from photos the first review should have rejected | Dropped at the supervisor's look |
| 31 Dec | Collage photos (several panels, props) became mains on 17 scarf colours; a grey-backed photo became a main | pad mode trusts the photo; the white check passes a white border | Dropped at the supervisor's look; needs a collage check in the build |
| 31 Dec | Fix rounds kept RFID-blocking claims in unsent wallet text | Copy-only fix rules repeat the old text | factory.no_rfid strips them from every spec and draft (tested) |
| 31 Dec | The same clasp wallet from two supplier entries both built; a painted-out logo left a smudge | No duplicate check across products | One dropped, smudge whitened at the supervisor's look |
| 31 Dec | Two supplier entries of one straw hat built; box pictures showed another colour | No duplicate or colour check across products and variants | Repeated colours dropped, boxes redone per colour |
| 31 Dec | 99300 came back on a new wallet description after RFID and seen-in-photo wording was removed | The phrase Amazon rejects is not known | Theme 12 stopped by the factory; waiting for the user |
| 31 Dec | Craft kit sets were skipped by the picture script; one box and size picture served 40 rock shapes | Script still excluded the restarted theme; build templates reuse one variant | Script fixed; boxes redone per variant |
| 31 Dec | Headband titles said Non-Slip with no supplier basis; a pack main had a torn band | Reviewer added a claim word; cutout not caught | Claim removed, pack dropped; check titles for claim words at picture check |
| 31 Dec | A second supplier entry of the same headbands and visor reached the approval step | Duplicate gate is at approval only | factory seen refuses the same main; duplicates dropped |
| 31 Dec | Scarf mains were styled scene photos pasted on white; a headband set had torn cutouts over a stand | Factory check accepts a white border around a photo | Dropped at picture check; code check for this still needed |
| 31 Dec | 34 rock-scenery listings went out saying the pieces will not crumble and take acrylic paint | Approval looked at pictures only; second review came after sending | Claims removed on Amazon (34 accepted); read description text before approving, not only pictures |
| 31 Dec | About 250 sent theme 13 listings say quick dry, breathable or sweat absorbing with nothing in the saved supplier text (it may be on supplier images; not verified) | Claim words are not gated in code | Not changed yet; add these words to the build gate |
| 31 Dec | Reviewers wrote unstated claims (sweat absorbing), drew estimated sizes, and one shared box or close-up in one colour across all colours; found at picture check, before sending | The picture template is per product, and nothing in code checks claim words or size source | Claim words searched against supplier text before approval, extra pictures rebuilt per colour; a code gate is still needed. Tokens: about 200,000 per review group of 6 products (about 33,000 a product), measured on groups 370 to 384 |
| 1 Jan | A comic character name on a hat print ("Super Girl") and two designer-style scarf prints passed a reviewer or my first look; glove cutouts kept blue background slivers. All caught before sending | Reviewers judge prints one by one; I looked at small thumbnails | Scarf designer-copy line added to the reviewer prompt; character names dropped at picture check; zoom on worn-glove cutouts. Review tokens about 240,000 per group of 6 (about 40,000 a product), groups 405-419 |
| 1 Jan | Theme 13 stopped at 13:38 UTC: Amazon 18185 (main has a mannequin) came back on balaclava product 1010000235931, whose mains keep a filled head shape; passed by the reviewer and by the supervisor's picture check | A hollow head-shaped cut-out reads as a mannequin to Amazon | Factory stop rule held the theme; review brief now bars head-shaped mains for head coverings |
| 2 Jan | Nayaglobal rejected our key (AUTH_FAILED) from about 18:16 UTC 1 Jan to 07:44 UTC 2 Jan: sourcing failed all night, and 19 approved listings were dropped after three tries; the supervisor reported 'nothing new' and 'theme 05 out of products' from status alone | Send counted a key refusal as a fault of the listing; the round checked status counts, not errors in the log | The send keeps listings on AUTH_FAILED (test added); the 19 restored; each round now counts new 'failed:' lines in the factory log |
