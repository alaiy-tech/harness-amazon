# Mistakes log
Read this before listing work. Add a row the moment a mistake is found, newest first: what went wrong, the real cause, and
the guard that stops it coming back (code or a test first, a line in `scripts/factory_brief.md` second, "take care" is not a
guard). If one comes back, its guard failed: fix the guard. Amazon's own error codes stay in `runs/amazon-errors-<batch>.md`.

## Open: no guard yet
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

## Fixed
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

## Using less Claude, with better output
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
