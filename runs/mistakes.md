# Mistakes and how each is now prevented

Read this before a listing run. Add a row the first time something goes wrong, with the fix that stops it coming back: code or a
test first, the review brief (`scripts/factory_brief.md`) second, a note only when neither can. Amazon's own error codes stay in
`runs/amazon-errors*.md`. This file is public: no keys, names or private addresses.

Prevented by: **code** (cannot come back unnoticed), **brief** (a reviewer is told; still needs sampling), **open** (not solved yet).

## Images
| Date | What went wrong | Cause | Prevented by |
|---|---|---|---|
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
- Wall tile sheets passed review with window-shaped reflections and two panels shown for one sheet (473205, 479477); a marble roll had a square of pattern as its main (291798). Now in the reviewer brief.
| 30 Dec | Reviewer called an earphone port a "round emblem" in the features image and a bullet (106777, 113060) | Caught at the look before sending; spec put right with mine.json. Brief now says a ringed hole with a cross is an earphone port |
| 30 Dec | A sling bag with the maker's name on a small round metal badge passed review (529971) | Caught at the look before sending; brief says zoom on metal badges, any lettering on them drops the product |
| 30 Dec | A suede belt bag was titled "genuine leather" though the supplier only says "genuine leather decoration" (825132) | Caught at the look before sending and reworded; check leather claims against the supplier's title |
| 30 Dec | A leather phone pouch with a green-red-green web side tab (a famous brand's stripe) passed review (765380) | Caught at the look and dropped; brief now says a famous brand's stripe or pattern means drop |
| 30 Dec | A bag main with a ghosted second strap passed review and the build checks (112135) | Caught at the look and dropped |
| 30 Dec | Close-up (features) crops of ring toys cut the product and kept a stray size mark (589371); a measuring line stayed on a main (021611) | Caught at the look; dropped the product and that variant |
| 30 Dec | A reviewer put one supplier size (18 cm) on mini, S and M variants, and a grey-background main passed the build check (022306) | Dropped at the look; brief now says never share one size figure across sizes |
| 30 Dec | Bad cutouts (background behind handles, ragged edges) on knitted bags passed the build check (767739, 772121) | Caught at the look and dropped; theme 04 now skips knitted and cartoon bags |
| 30 Dec | A hat and other background objects stayed in two bag mains after cutout (768928) | Caught at the look and dropped; main_ok does not catch this |
| 30 Dec | Reviewer passed a strap with a brand-style check stripe (049798) | Dropped at the look; the brief already says so |
| 30 Dec | A main that was a blurry fragment of a tiny source crop passed the build check (205857); a '10 pc/Pack' supplier title was listed as one piece (189346) | Caught at the look and dropped; open: code check for tiny source crops and pack counts in supplier titles |
| 30 Dec | Crops from a framed collage left stray lines in mains, and a full-bleed photo passed as a main (002775) | Dropped at the look; open: main check should require a white border |
| 30 Dec | Reviewer used an in-use photo showing bank cards with a payment logo (107386) | Image removed at the look |
| 30 Dec | Box captions read '1 x 1 x'; mains with a window reflection (313834) and on a grey-blue background (322776) passed the build | Captions fixed in code; both sets dropped at the look; open: main check should require a white border |
| 30 Dec | A painted-out watermark left a smudge (338061) and scene photos passed as mains (442572, 322776): reviewers accept these | Dropped at the look; brief and main check need 'product on white only' |
| 30 Dec | Foam panel spec kept the supplier's bare 25 g for a 30 x 30 cm parcel; specs with `variants` inside `template`, or a features block of one item, failed to build | brief: weight includes packing; `variants` sits beside `template`; always add a box image |
| 30 Dec | Reviewer passed a bag with a faint tone-on-tone maker's logo (Dickies-like) on the front pocket; only a zoom showed it | supervisor zooms the front of any bag flagged by check_logo |
| 30 Dec | Reviewer passed mains with items inside a clear bag, a cap mangled by cutout, and a second copy of a design already dropped | brief: a clear bag main must be empty; look at each cap/part whole; supervisor checks every main |
| 30 Dec | One pair of gloves priced on a 485 g supplier weight (Rs 1,755); leather label patches passed review on 2 glove products | supervisor checks priced weight per built set; brief: any sewn label patch is a maker's mark |
| 30 Dec | open: TOUCHES THE EDGE fires when only a colour/size banner or backdrop reaches the frame, dropping good products (4 of 6 wall products in one batch) | to do: measure the edge after cropping banners, with a test |
| 30 Dec | 8560 on a padded foam "bedside cushion" panel filed as STICKER_DECAL (theme 18); dropped rather than retried | open: avoid cushion/anti-collision wording for stickers, or learn the right product type |
| 30 Dec | Tape roll size image drew the 10 m length as a horizontal arrow; a cut-off main and a wrong caption passed review | open: size image for rolls must label width only; supervisor checks size images, not only mains |
| 30 Dec | open: theme 14 hints offer no product type for bike frame bags, wall bike hangers or reflective vests, so good products are dropped | to do: add the right types to the hints (factory.py product_types) |
| 30 Dec | Reviewer spec with per-variant image item lists (template "items": "{box}") crashed the build 3 times and the product was dropped (1010000292635) | open: brief to say items must be written in the template; code to report a clear error to the reviewer |
| 30 Dec | Reviewers wrote features_photo with a "photo" key, two identical close-ups, or a wrong front/rear caption; supervisor caught them | open: build step to refuse identical features crops |
| 30 Dec | Reviewer passed a tile set of a supplier brand with registered designs, captioned "5 pieces of one design" though each set is 5 mixed designs | brief: drop on 作品登记/版权 in the description; check set contents against the description's style pages |
| 30 Dec | Background cutout tore the edges of flat wallpaper sheets whose photos were already on white (main mode missing in the spec) | open: code to default to pad when the photo is already white |
| 30 Dec | Mains cropped as thin slivers from a group photo of rolls, neighbour roll showing (1010000279144, 288113) | brief: never a crop from a group of rolls as a main |
| 31 Dec | Mains that are cropped close-ups (rolls cut off) or show two units passed the reviewer and the build gates (1010000002625, 582013) | open: build gate to refuse a main whose product reaches the crop edge |
| 31 Dec | Background cutout shredded flat tile mains into fragments (1010000519310, 476989); reviewer verdict and build gates passed them | open: gate to refuse a cutout that keeps only a small or scattered share of the crop; flat sheets use crop or pad, never cutout |
| 31 Dec | Reviewers leave out "theme" (WIND_CHIME, WALLPAPER) when no list value fits, stalling the product | open: brief to say always pick the nearest theme (Urban) |
| 31 Dec | Factory killed out of memory (3 photo workers plus 3 builders, peak 8.7 GB); nothing reported why until dmesg | run with --workers 2 on a 16 GB cloud machine; the watch reports when the factory is gone |
| 31 Dec | Main set to "crop" mode skipped the white-background check: a photo on straw and grey built as a main (1010000281403) | open: not_white must be judged on the source crop for crop mode; use crop only for photos already on white |
| 31 Dec | Supplier magnifier icon copied into mains; size-chart crop with cut text used as an image | look at every main; inpaint the corner icon; never crop a size chart through its figures |
| 31 Dec | Reviewer put inpaint boxes over numbers printed on the product (hopscotch sticker 1010000441272), smearing the main; build gates passed it | open: brief to say inpaint only supplier text and size figures, never anything printed on the product |
| 31 Dec | A crop of three touching rolls passed as the main of a one-roll listing (1010000305940); the three-item gate counts separate blobs only | open: supervisor checks roll mains; brief to say one roll per main |
| 31 Dec | Reviewer filed a chain brush as CLEANING_AGENT (a chemical category) because no brush type was in the hints | open: hints must offer a brush type; supervisor checks product_type on new kinds |
| 31 Dec | The same chain brush came as four supplier products and the reviewer wrote all four (caught one duplicate, missed three) | open: the built-main duplicate check should compare across products waiting to be approved, not only listed ones |
| 31 Dec | Shoe boxes built with Nike sneakers (logo visible) as the contents; reviewer passed them | open: brief must say props with a brand logo drop the photo too; look at every main |
| 31 Dec | Text inpaint over a boot bag cut pieces out of its bottom in all three mains | open: an inpaint box touching the product outline should fail the build |
| 31 Dec | Copied this branch's brief over Pradyun's and dropped two rules added there (restored minutes later) | diff against the target branch before copying a file across; add lines, never replace the file |
| 31 Dec | A Claude reviewer and the factory's OpenRouter fallback reviewed the same two products | the queue pickup now marks the queue as asked, so the fallback holds off 10 minutes |
| 31 Dec | Reviewer built a desk organiser main full of items that don't ship (phone, earbuds, remote, pens) | brief already forbids it: look at every main |
| 31 Dec | Reviewer asked for cutouts from wood-floor photos of clear-lidded boxes; mains came out ragged with holes | brief already says a cut-out main must be whole: look at every main |
| 31 Dec | The factory was killed for using too much memory (2 workers, several helper scripts at once) and stopped without a message | the watcher reports 'factory not running'; restart with the same command, it goes on from saved state |
| 31 Dec | Reviewer passed a shoe brush with the maker's name printed on its handle | caught by looking at every main; brief already drops brand names |
| 31 Dec | Reviewer used a gym photo with Nike shoes as the in-use image | caught by looking; brief already drops any photo with a logo on props |
| 31 Dec | A second branded shoe (Under Armour) in an in-use photo passed the reviewer | caught by zooming in; in-use photo removed |
| 31 Dec | Factory killed out of memory a second time | now started through a loop that restarts it after a crash |
| 31 Dec | Reviewer built a listing from flat coloured strips with an untrue 'rounded ends' feature | caught by looking; dropped |
| 31 Dec | Supplier dimension lines and cut headlines left in built images passed the reviewer (8505, 832905, 362288) | caught by looking; variants or images removed |
| 31 Dec | Organiser mains full of pens and notes that do not ship passed the reviewer again (834506) | caught by looking; dropped |
| 31 Dec | Features images of blurry, meaningless crops passed the reviewer (834436) | caught by looking; dropped |
| 31 Dec | Gym photo with branded boxing gloves and a poster used as in-use image (834470) | caught by looking; replaced by a box image |
| 31 Dec | Yellow decoration marks left on white mains passed the reviewer (834522) | caught by looking; painted out |
| 31 Dec | In-use photos of a differently bristled brush passed the reviewer (381943) | caught by looking; dropped |
| 31 Dec | Film swatch close-ups used as main and repeated across all images (496981, 17 variants) | caught by looking; rule added to the brief |
| 31 Dec | Dimension line left on the main again (293146) | caught by looking; dropped |
| 31 Dec | Added a brief line that contradicted the existing filled-organiser rule without checking the brief first | read the whole brief section before adding a rule; line removed |
| 31 Dec | Dimension line left on a main again (775513 blue) | caught by looking; variant dropped |
| 31 Dec | Bags with a sewn SPORT leather patch passed the reviewer (118050; CLAUDE.md says no patch) | caught by looking; dropped |
| 31 Dec | Sticker mains and size images kept the supplier's black frame line (158460) | caught by looking; painted out the outer frame before approval |
| 31 Dec | Tile-set mains kept a grey backing box, foam panel mains had corner specks (582093, 287265) | caught by looking; whitened before approval |
| 31 Dec | Features images that only repeat the whole product or keep dimension lines (459090, 143047); SPORT patch bags again (772754) | caught by looking; rebuilt with a box image, patch bags dropped |
| 31 Dec | Cutout ate the spots of a leopard print (769958 yellow); VOGUE poster in an in-use photo; same desk organiser reviewed twice (527279) | caught by looking; variant dropped, photo cropped, duplicate dropped |
| 31 Dec | Fix requests from the factory were never sent back to a reviewer (my queue script counted them as already reviewed), so those products sat unlisted | queue script re-sends a task newer than its last review file |
| 31 Dec | Maker's metal badge read as a plain button and a chair left behind the bag on the main (770497) | caught by looking; dropped |
| 31 Dec | Sheet mains cropped from a side-by-side sample kept the next sheet's edge as a line (005712) | caught by looking; crop inset |
| 31 Dec | Cutout removed the white squares of a knit bag, leaving holes on the main (771593) | caught by looking; dropped |
| 31 Dec | Readable maker's name on a buckle, grey backdrop on a main, hat-only listing showing the whole set (602156, 021395) | caught by looking; variants dropped, backdrop whitened |
| 31 Dec | Cutout broke or smeared the lower edge of knit bags (767443: 3 of 4) | caught by looking; variants dropped |
| 31 Dec | Pet police costume shows a toy pistol (567693) | caught by looking; variants dropped |
| 31 Dec | Size text and stray marks left on white mains (537057, 499898); collar patch with painted-out maker's name passed review (585204) | caught by looking; text painted out; collars dropped |
| 31 Dec | Band mains cut into fragments (599028); painted-out text smudge left on brush tops (381361) | caught by looking; dropped |
| 31 Dec | Cutout broke bag handles and kept a plant (771047); a size arrow showed length across the width (484285 grey) | caught by looking; dropped / size image removed |
| 31 Dec | Red underlines and dimension arrows left on mains (446595, 833013); features captions claimed shoes that the crops did not show (389487) | caught by looking; painted out / features swapped for a box image |
| 31 Dec | Features image showed the whole five-band set on single-band listings (833807) | caught by looking; rebuilt with crops of the sold band |
| 31 Dec | Two supplier products shared the same band photos, so seven listings would have been duplicates (788740 = 834426) | caught by looking; duplicates dropped |
| 31 Dec | Embossed maker's monogram on brush handles judged decoration (375683, 151638); same brush built twice (138119 = 172265); pack variants whose bag and box no photo shows (833630) | caught by looking; dropped |
| 31 Dec | Handle listings duplicated across supplier products (834410/834409); a tablet and many organisers in an in-use photo (279342) | caught by looking; duplicate dropped, photo removed |
| 31 Dec | In-use photo showed a KitchenAid-style stand mixer (078457) | caught by looking; photo removed |
| 31 Dec | Cutouts of see-through holders lost their bases and kept dimension lines (488008) | caught by looking; variants dropped |
| 31 Dec | Knit fawn close to Disney's Bambi, clothes rod left in a cutout (769126) | caught by looking; variants dropped |
| 31 Dec | In-use photo of one resistance band also showed the whole unsold set (834478) | caught by looking; set painted out |
| 31 Dec | Leash features images were cut rope fragments with captions they did not show; lettering woven on handles, likely a maker's name (585172) | caught by looking; redrawn from the main, lettered variants dropped |
| 31 Dec | Features images of thin tools were slivers; a dental case main kept stray lines that painting could not clean (508110) | caught by looking; close-ups redrawn, that variant dropped |
| 31 Dec | Dimension lines left beside a clear document rack (082804); gloves differing only by gram weight built as separate variants (484271) | caught by looking; dropped |
| 31 Dec | A plain foam tube grip passed as a pet rope grip, with an in-use photo of a different straight white tube (110547) | caught by looking; dropped |
| 31 Dec | Maker's name in Chinese stamped on the zip pulls, missed by the reviewer (459078) | caught by zooming; dropped |
| 31 Dec | White shoe bags carried an in-use photo of a different navy bag (575636); a band set's box text listed a door anchor no photo shows (508379) | caught by looking; photo removed, set dropped |
| 31 Dec | In-use photo for a single massage ball showed four balls (783315) | caught by looking; photo removed |
| 31 Dec | Desk mat mains showed the mat and a rolled copy as two items (445174); cutouts lost most of the product (461272, 575637) | caught by looking; roll painted out, broken ones dropped |
| 31 Dec | Massage ball cutouts kept a hard-edged grey shadow patch (784491) | caught by looking; shadow painted white |
| 31 Dec | Desk mat in-use photo had a painted-over smudge and Chinese on a monitor; one photo served sizes of a different shape (459886) | caught by looking; photo removed, true-shape size drawing added, odd size dropped |
| 31 Dec | Desk mat in-use photo showed a Coca-Cola cup (017354); its two small sizes have a different shape from the photo | caught by looking; photo removed, small sizes dropped |
| 1 Jan | The edge check marked whole products on busy backgrounds "not for a main", so good variants were dropped (033634: 15 of 18) | code: images.edge_mark, the cutter decides between "not for a main" and "only if all shows" |
| 1 Jan | A coiled band's size image drew the 120 cm arrow across the coil (833679) | caught by looking; arrow replaced with a length line |
| 1 Jan | Amazon code 8560 (no barcode exemption) came back for CABLE_TIE: a reviewer hint can't fix it (438292), theme 32 stopped | open: drop the product type; code should skip a type refused with 8560 |
| 1 Jan | Features images cut from a coiled tube showed only fragments (835217), again | caught by looking; redrawn from the built main. Open: code should draw features from the whole main when the close-ups cut the product |
| 1 Jan | Hand gripper in-use photo was a collage with two models and a different blue gripper (789466) | caught by looking; photo removed |
| 1 Jan | Features images of a hobo bag were fragments (033469); a size arrow under a wide tote carried the height (809631) | caught by looking; redrawn. Open: code should label the arrow with the side it spans |
| 1 Jan | Fragment close-ups again (834396, 033469, 835217) | brief: features only when each close-up is a whole part, else box |
| 1 Jan | The restart marker runs/batch/_drain stayed after a restart, so nothing new was sent for 70 minutes | code: the factory removes it at start |
| 1 Jan | 27 products (332 variants) dropped as 'missing attributes': each fix round rewrote the spec and lost attributes given earlier | code: carry_over keeps them and derives size_info, capacity, style; brief: pocket and compartment counts for totes. 11 revived by code, the totes sent back once |
| 1 Jan | Canvas totes (810285) had notches cut out of the bag; a pink shoe bag kept the supplier's measuring line and scraps; in-use captions showed two racks / many bags without saying one is sold | caught by looking; dropped, painted out, captions redrawn. Open: code should reject a cutout whose outline lost large bites |
| 1 Jan | Bags dropped at build with KeyError capacity: the spec named {capacity} per variant but gave no values | code: computed from each variant's size; dropped ones revived |
| 1 Jan | Tote size arrows showed the height (186367, 809631); a maker's leather patch (773133), a clothes peg (773562), room-photo rods (480544) in mains | code: no arrow on TOTE_BAG; the rest caught by looking |
| 1 Jan | Cut-out removed a bag's chain strap (597509); two products were the same shoe bag (595469, 595484) | caught by looking and by seen's same-main check |
| 1 Jan | Boot bags (470885): most cut-outs ate holes in clear panels or kept supplier lines; foldable bags kept inpaint smudges; pack-of-2/3 mains showed one bag | dropped or painted out by eye. Open: code should draw N units on a pack main from the factory too |
| 1 Jan | Bag mains carried a folded-pouch inset (792898); a main showed two straps or views (833627); an in-use photo had large marketing text (784344) | inset painted out, doubtful variants dropped, text cropped. Open: brief should say no inset in a main |
| 1 Jan | Tote cut-outs ate light fabric and kept a lamp (580119); a set-of-5 main showed four bands (832933) | both variants dropped by eye |
| 1 Jan | Diagonal band cut-outs were eaten or notched (449572); pink shoe bag kept a supplier dimension line (595545); in-use photo of one colour used for all without saying so (832932) | damaged variants dropped, caption says which colour. Open: code should reject cut-outs with large bites |
| 1 Jan | Two supplier products of the same resistance band sets nearly both listed (832933, 479816) | same-main guard caught it; drop the repeats before using --same yes |
| 1 Jan | Size image drew a 5 cm arrow across a 60 cm band set (449565); mains hung on a coat stand with a jacket (034341) | redrawn without arrows; product dropped. Open: no width arrow unless the dimension matches the longest side |
| 1 Jan | In-use photos showed other brands on shoes (Nike swoosh 317711, SKECHERS insole label 319463) that reviewer and I first passed | 317711 dropped; label painted out before send. Open: brief should say to check shoes and props in in-use photos for logos |
| 1 Jan | A features image showed other colour sets that are not sold (833814) | product dropped. Open: code should draw features only from the sold variant's photos |
| 1 Jan | Mains from room photos kept a hand (046390 red), a hanging rod (033460), a cut chain (535490 blue) | variants dropped. Open: brief should reject mains of hung or held bags |
| 1 Jan | Balance pad cut-outs came out torn (579646); two supplier products of one grey knee pad pair (787526) | dropped. Open: same-goods check across products of one batch before review |
| 1 Jan | New search term 'stretching strap' returned clothing and bags, costing reviewer tokens | term removed. Open: after adding a term, look at its first results' titles before it feeds reviewers |
| 1 Jan | Polishing cloths given product type TOWEL: two fix rounds, then dropped (524737, 524739) | Open: hints should not offer TOWEL for a cleaning cloth; use CLEANING_CLOTH and check the preview on one first |
| 1 Jan | Search term 'yoga blanket' gave 9 drops of 10 (throws, beach towels, brands) | term removed |
| 1 Jan | White towel erased by the cut-out (580156); in-use photo with another towel and supplier text on it (010762) | dropped; in-use image replaced by a box image. Open: code check for a main that is mostly holes inside its outline |
| 1 Jan | Roller mains kept the supplier's dimension line and grey backing (149852); size image put a length across a hammer's head (442870, template used width_cm) | cleaned and redrawn. Open: template length on an upright item must be height_cm |
| 1 Jan | In-use photo showed red cable handles, not the grip pads sold (115147) | photo removed. Open: the reviewer brief should say an in-use photo must show the very product |
| 1 Jan | In-use photos of another bag shape (766446) or another boot insert (449318); caption said shoulder while the bag was held (765903) | replaced, dropped or recaptioned. Open: same as above, the brief should require the very product and a caption that matches the photo |
| 1 Jan | Main kept a wooden frame behind a bag, another a black knob above it (050166) | variant dropped, knob painted out. Open: brief should reject props touching the product |
| 1 Jan | Shoelace listings claimed '1 pair' (481648) or 'one shoelace' (758987) though the supplier states no count | held unsent until the count is known. Open: ask whether laces ship as a pair |
| 1 Jan | Search term 'knee sleeve sports' returned dresses | term removed and its waiting products dropped. Open: check a new term's first titles before it feeds reviewers |
| 1 Jan | Plant and tulips left beside a bag in its main (034613) | plant painted out, tulip variant dropped. Open: brief should reject props in a main |
| 1 Jan | A white shutter showed behind a bag's handles in the main (598168) | painted out. Same open item: brief should reject props and backdrops |
| 1 Jan | Five heel-cover mains were blurs, crops too small to show anything (133513 006-010), and passed every gate | variants dropped. Open: the build should refuse a main cut from a tiny or flat crop |
| 1 Jan | Heel covers claimed 'one cover' though the supplier states no count (133513) | held with the shoelaces until the count is known |
| 1 Jan | One straw tote came as two supplier products (773459, 773460) | second dropped. Open: same-goods check across products |
| 1 Jan | Cut-out left holes in a tote, and the sibling variant's size and box images are drawn per variant (046147 001) | holed variant dropped. Same open item: reject cut-outs with holes |
| 1 Jan | In-use photos showed a different bag (772115) and two bags at once (034936) | both products dropped. Same open item: brief must require the in-use photo to show the very product alone |
| 1 Jan | A wooden peg and board showed behind a bag's handles in the main (598058) | painted out. Same open item: brief should reject props and backdrops |
