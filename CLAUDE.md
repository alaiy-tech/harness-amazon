Hand mechanical work to a Haiku subagent, and only go deep yourself on hard tasks

# Amazon bets harness

Goal: 100 orders/day on Amazon.in (account eshwar) by February 2027. A bet is one Nayaglobal variant listed
(`new`) or one existing listing reworked (`enhance`). Bets are experiments: never kill one. Losers are flagged in
the tracker; for winners, add up to 3 similar variants as new bets. Read `rules` (the tool) before any photo or
listing work. Code style: KISS, DRY, no docstrings, short comments only where non-obvious.

## Global instructions for every agent (the user, 29 Dec 2026)
Every account, session and subagent follows these; where a section below differs, these win.
- **3 to 4 images a listing**, in this order: 1. the product alone on pure white (main); 2. a lifestyle photo, the product in use;
  3. a dimensions image; 4. features or what's in the box, when it helps. No real in-use photo: use 4 in its place. No size
  stated by the supplier or on a photo: skip the dimensions image, never draw an estimate.
- **Translate only when needed**: only while a product has fewer than 3 photos free of Chinese. Otherwise use the clean photos.
- **Text must be good**, not just valid. Title: brand, then the words a shopper would type for this product, then the spec, size,
  colour or count that decides the purchase. Bullets: one real buying reason each (use, material, size, fit, what's included).
  Description: what it is, who it's for, how it's used, natural English. Search terms: synonyms and other names shoppers use,
  no word already in the title, close to the 240-character limit. Only facts the photos or supplier's data back up. The rules' limits still apply.
- **Nayaglobal allows 120 requests a minute** over all accounts together. `NAYAGLOBAL_PER_MINUTE` is one machine's share: 30 each
  (the default when unset).
- **A listing is done only when** (the user, 29 Dec 2026) it is live on Amazon and buyable, has no Amazon error 48 hours after that, and none 7 days
  after that. An error or a lost buy button starts the count again once put right. Targets count done listings; "accepted" or "sent" is not done.
- **Log every mistake** (the user, 29 Dec 2026) in `runs/mistakes.md`: read it before a run or listing work (review subagents: no, the brief
  covers it). Add each new one when it is found, with its cause and what now prevents it (code or a test first, the brief second), and
  commit it. Keep lowering Claude tokens per listing while quality goes up; record what was measured there, and any measured way to use
  less Claude without losing quality.
- **Spend fewer Claude tokens** (the user, 30 Dec 2026). Measured over 3,217 listings: the supervising session was about 95% of the cost,
  because it re-read about 264,000 tokens at every step. So, in every session:
  1. Keep the supervising conversation short: compact it, or hand over to a fresh one, every 100 to 200 listings. `runs/batch` and `work` exist
     only on the machine that runs the factory: send or finish what is ready there before moving to another machine.
  2. Work in rounds, every 20 to 30 minutes: new products, finished images, approvals and posts in one go, not a step per alert.
  3. Give each reviewer 5 or 6 products (30,000 to 45,000 tokens a product, against about 162,000 for one alone).
  4. Photos that cut the product off are never the main; check before writing any text.
  5. Look up every field Amazon needs for the product type before writing the text, those it asked for earlier included.
  6. A new kind of product goes out as one product first; the rest once Amazon has cleared it.
- **Scaling without losing quality** (the user, 30 Dec 2026), in `scripts/factory.py` and `rules/factory.json`:
  - A family parent takes at most 6 variants; a product with more is split into several parents (`family.size`). One split product goes first:
    set `family.split_accepted` true only once its parents and children show no Amazon issue after a few hours.
  - `one_first`: a new kind (search term and product type) goes out as one product; the rest once it is buyable and not held.
  - Approval by exception is being tested, not on: every built product records `unsure` (why it would still need eyes). Record each one you
    reject or fix that had none: `factory.py miss <batch> <product> "<why>"`. After 100 clean listings (`factory.py exception <batch>`) with no
    miss, passing clean products unseen may be switched on, still checking 1 in 10. Any miss: no, and say what slipped through.
- **Theme owners**: account Alaiy works on 02, 05, 12, 13, 21 and 27 until each is complete (about 1,500 live). Others leave these six
  alone and add their own themes to this line before starting.
  Branch `claude/determined-noether-r8rd0l` runs account Alaiy's six. The session on branch `claude/zen-ramanujan-z04pr6` works on 04, 10, 14, 18
  and 26 (from 29 Dec 2026), and fills each to 1,500 before taking any other (the user, 30 Dec 2026).
  Themes 30 to 36, added that day with the user's approval, and 03 and 08 are free for another account.

## Branches
`Pradyun` is where Pradyun's listing work runs (from 28 Dec 2026). Commit new rules and code here. Only a rule meant for
everyone goes to `main`. Bring `main`'s changes in with `git merge origin/main`.

## Before any harness work (Varun's rule)
1. `run_options`, then ask Varun which source to take products from, listing the `sources` it returns (what the harness
   can already use). Wherever he names, sourcing starts there; filtering and everything after follow from it.
2. Check `modal`: `ok` must be true. Photo work uses Modal up to $750 a month, then our own AWS server (`gpu_server/`), up to $30 a
   month more; its first photos wait about 8 minutes while it starts. If `ok` is false, stop and tell him.
3. Ask where the listings should end up, listing the `destinations` it returns. Then `start_run(source, destination)`.
   Sourcing tools refuse any other source, and listing tools any other destination, until a new `start_run`.
4. Check `cloud_run` in the same `run_options` reply; if it is missing, set it up with the person (next section).

## Bulk listing and Claude use
With 100 or more drafts ready use `list_feed` (one Amazon bulk feed), not `list_bets`. Keep a ledger of Amazon error codes in
`runs/amazon-errors.md`: fix each code at its source the first time, so it does not come back. Claude work goes to a fresh,
short-lived subagent per product with only the rules and that product's packet: never one long-lived reviewer.

## Never overwrite a listing
An N-pack of one variant is its own bet and SKU, `<variant id>-<N>PK`: the listing code prices and weighs N units (the fixed fee
once), sets the unit count to N, and `build_product` draws the main with N of them.
The account holds far more SKUs than the bets store knows. A new listing or family parent goes only to a SKU that
`amazon.listing(sku)` says is free; `list_bet`, `list_bets` and `list_feed` check it. Own scripts that put or feed must too.

## Running the 20 batches: holds and stops (28 Dec 2026)
One session per batch, up to 5 review subagents at once. Amazon code 100521 (listing held for review) clears by itself:
record it, send no more of the held product or ones like it, carry on. Stop listing and report if at least 3 products are
held at once and they are over 5% of the session's listed products (not listings), a hold lasts over 48 hours, any other
error code comes back after its fix, Amazon sends an account warning, or a usage or spend limit is reached. Error ledger: `runs/amazon-errors-<batch>.md`; read the others' before
listing. Before a listing goes: no brand, patch, character or "Made in China" label in any image, the main shows the whole
product, and no SKU is overwritten. Don't post to Slack unless asked.
Price over twice the term median: skipped in batch 10 only (the user, 28 Dec). Other batches note it with check_bet.

## Volume first (the user, 28 Dec 2026: the goal is 30,000, the number one objective)
On this branch gate only on what is necessary: category and product restrictions, no brand, character or Chinese content, at
least 3 true images, price formula and caps (margin and landed cost), real weight, no overwriting, the hold and stop rules.
Everything else never drops a product:
- No size figure: estimate the dimensions from the photos, list, `check_bet` it.
- No real weight (the user, 29 Dec 2026: the supplier doesn't give real weights, so Rahul can't either): when Nayaglobal's
  weight is missing, a placeholder (1 g, 50 g, a round figure many unlike products share) or plainly wrong for the product
  (a soft hat at 1.3 kg by package volume), estimate the shipping weight from the photos, size and material, packaging
  included, and round up, since a low estimate sells below cost. Put it in `weight_g` with `weight_source` "estimate: <how>",
  price on it and `check_bet` it. A weight or size shown on an image still beats an estimate (R96). The Rs 3,000 and 2 kg
  caps apply to the estimate. This replaces "never price on an estimate" on this branch.
- Demand: don't skip terms or products for low sales and don't spend time searching demand; a one-line note is enough.
- A doubtful or weak image: drop that image, not the variant, while 3 good ones remain. Drop for a brand or Chinese that is
  really there on the product, not for a suspicion or an OCR misreading you have looked at.
- Review once per product and reuse it across its variants; per variant, check only what differs. List every passing variant.
- Theme supply short: widen to neighbouring kinds within the theme before calling it finished.

## Claude usage limit: day and night (the user, 28 Dec 2026)
Night (7 PM to 9 AM India time): use the whole 5-hour limit; reaching it is not a stop, carry on after it resets.
Day (9 AM to 7 PM India time): use at most 75% of each 5-hour limit, including a window that began before 9 AM.
A session can't read the percentage, so the parent session paces the day by how many batches run.

## Animals in photos, and cost per listing (the user, 29 Dec 2026)
- Exception to R44 and "only what ships": a pet bed, garment or accessory may show an animal using it or wearing it, main
  image included, wherever that makes the product or its use clearer (dog clothes especially). The animal is not sold:
  no animal in the title, bullets or unit count as an item, and add a later image captioned "Pet shown for illustration
  only. Not included." White background, no brand, logo or Chinese text still apply. Send 5 first and check holds and issues.
- Bike and car items: BLUEGEARS. Where Amazon's preview refuses BLUEGEARS (8560), keep the draft, don't switch brand.
- The goal is the final listing count, so spend Claude usage carefully: Haiku subagents do first-pass review and
  mechanical work, Sonnet takes only doubtful cases (brand, character, what ships) and checks a sample of 20 per batch;
  review once per product; send with list_feed; keep each subagent's context to its own products.
- Tell every subagent in its brief: review only; never call claude-code-remote tools (no archive_session, no
  send_message); return the result to the session that asked.

## Fable usage (the user, 29 Dec 2026: "I have a lot of Fable usage. You can use that 100%.")
Review subagents run on Fable (`"claude": {"model": "fable"}` in `rules/factory.json`; `factory.py queue` prints it), up to
5 at once day and night: the daytime 75% cap no longer applies to Fable work. Outside the factory, start review subagents
with model fable too. He added: "Because Fable is very powerful, you can batch and do like gigantic sets at the same time. Like max out its
capacity." So each Fable subagent takes a large set of products (`per_subagent`, 12 to start; raise it while results stay
complete and correct, lower it if a subagent runs out of context or skips products). Review only, no session tools.

## Image ladder and reviewer (the user, 29 Dec 2026)
Build each listing's images in this order and stop as soon as there are 3 to 4 good ones:
1. Photos with no Chinese on them: white background (cutout) for the main, upscaled if small; all done locally where possible.
2. Our own drawn images in English: size and dimensions, then features or what's in the box, stating only attributes we
   know are true (from the supplier's data or measured), never a guess.
3. Only if still under 3: a photo whose Chinese is translated and written back.
4. Only if that fails too: image generation (OpenRouter), as already ruled.
One or two clean photos are enough when steps 1 and 2 together reach 3 images (this replaces "at least 3 true images"
in Volume first): a true main on white plus drawn size and box or features images.
A photo with Chinese text is not used while steps 1 and 2 give 3 images. Chinese on the product itself drops the photo.
Reviewer: Haiku subagents while Claude usage allows, OpenRouter automatically when the limit is hit, so a run never
stops on a limit. The daytime 75% cap stays. Upscaling stays on the GPU until the user has seen the comparison samples.

## Running a batch with the factory (29 Dec 2026)
`scripts/factory.py` does a batch unattended; a session only supervises. Start it once per container, in the background:
`nohup uv run python scripts/factory.py run <batch> [<batch>...] >> logs/factory.log 2>&1 &` (after `start_run`). It sources
from the batch's terms in `rules/factory.json` (`terms`, then `wide` when they run dry; edit them any time), cleans photos,
builds, runs our gates and Amazon's preview, sends with `list_feed`, reads back, and writes `runs/amazon-errors-<batch>.md`.
Every step is saved in `runs/batch/<product>/state.json`: after a kill or restart, run the same command and it goes on.
- Supervise with `uv run python scripts/factory.py status`: one JSON line per batch (products, waiting_spec, waiting_verdict,
  ready, sent, live, held, dropped by reason, codes, per_hour, peak_mb, `stopped`, `supply`). Don't read its log into context.
- Feed the reviewer: `uv run python scripts/factory.py queue <batch>` prints one JSON line per subagent you may start now
  (it keeps to `claude.day` / `claude.night` in `rules/factory.json`, with `claude.per_subagent` products each, 4 by
  default: a subagent's fixed cost is about 105,000 tokens, so several products share one). For each line start one
  subagent of type `listing-reviewer` (only Read and Write, about a third of the tokens) with the line's `model` and exactly its `prompt`, nothing added. When `queue` has not been called for 10 minutes
  (the usage limit), the factory sends waiting tasks to `harness.review` (OpenRouter) by itself, and comes back to Claude
  when `queue` is called again. That needs `harness/review.py` on the branch: while it is missing (29 Dec, being written),
  tasks simply wait for a subagent, and a batch stalls at the usage limit.
- The build step itself refuses a main that is not on white, a main with three or more separate items for a listing of
  one, claims the supplier's data does not state (waterproof, dustproof...) and a fixed in-use photo with no "Shown in".
- A product with no supplier weight is priced on the reviewer's estimate (`est_weight` in status counts those listed).
  `factory.py unpark <batch> <log file>`, with the factory stopped, brings back products skipped earlier for no weight.
- Photos: text reading and masks run on this machine and translation is one small OpenRouter call per product (the
  defaults, `PHOTO_READ=local PHOTO_TRANSLATE=openrouter`: SETUP.md "Photo work without Modal"); upscaling stays on the GPU.
  One factory process per container.
- `live` counts only listings Amazon marks buyable, which follows the send by minutes to hours; `on_amazon` has an ASIN.
- `stopped` is set by the hold and stop rules (3 products held and over 5%, a hold over 48 hours, an Amazon code back after
  its fix, the bets store or photo spend failing): report it to the user; `factory.py resume <batch>` only after a person decides.
  `supply: exhausted`: add terms. A held product's search term is paused until the hold clears.
- `factory.py sample <batch>` lists 20 sent products for the Sonnet check. Commit the ledger after each session.
## One-call review (tested 29 Dec 2026, used only when asked for)
`scripts/review_one.py review <product id>`: the script cleans the photos, one OpenRouter call (`harness/onecall.py`, Haiku 5.5,
about $0.003 a product) returns the product and variant decisions, image picks and draft text as JSON. It lists nothing. Results on
50 decided products: `runs/onecall-test/RESULTS.md`. Good as the first-pass brand, character and Chinese check; its image picks
still need a look, and a variant whose own photo the cleaning dropped needs a hand repair.


## Batches
The 27 approved themes are in `rules/batches.json`, about 1,500 listings each. Put the theme's number in the draft as `batch`
(e.g. "01"). `bets_summary` reports each batch under `by_batch`; the tracker rows carry `batch`.

## The cloud run
A Claude scheduled task ("Amazon bets: cloud run") that lists in the cloud, following `cloud_run.md` with the choices saved for it. Each Claude
account has its own, with its own name, product claims and mark on its bets, and all count towards one goal; several work side by side without
taking the same products. `run_options` gives this account's in `cloud_run` and the others' in `other_cloud_runs`. At setup and before a run:
- **This account**: `RemoteTrigger` `get` with its `id`. Found: fine. Paused is fine too: someone paused it, so say so and never turn it
  back on unasked. Not found (404): treat it as missing. Any other error: tell the person, create nothing.
- **"missing"**: this account has none, even when others do. `RemoteTrigger` `list` first: a task with that name is it, so only its choices are
  needed. Otherwise create it. Suggest the choices the other accounts' runs have.

Setting it up starts like a normal run, and the person chooses everything. Never fill in an answer for them; give the default as a suggestion:
1. `run_options`: which of the `sources`? (`eshwar_listings` can't run in the cloud.) For `nayaglobal`, also which products: `clicked` (those
   whose Amazon listings got clicks) or `plan` (siblings, then `selection_plan`'s terms). `cj` is always `plan`.
2. `modal.ok` must be true. If not, stop and tell them.
3. Which of the `destinations`?
4. How many variants at most per run (default 3,000), how often (default every 2 hours; a run takes up to 2), and at how many live
   bets in all, whoever listed them, to stop (default 50,000)?
5. Show all the choices and create the task on their yes. Load the `schedule` skill for the request's shape: their schedule in Asia/Calcutta
   (every 2 hours is `CRON_TZ=Asia/Calcutta 50 1-23/2 * * *`), model `claude-sonnet-5-6`, this repo, tools Bash, Read, Write, Edit, Glob,
   Grep, no connectors, and the message "Read cloud_run.md in this repo and follow it exactly: it is the whole task. Your run's
   name is NAME." with `cloud_name` from `run_options`.
   It needs this account's cloud environment "Harness", which holds the keys. If there is none, stop and ask the
   person to make it at claude.ai/code with the names in SETUP.md step 3, typing the keys in themselves: never read, print or send a key.
6. `save_cloud_run` with its id and all the choices, then give them its link.

To change a choice later, ask the same way and call `save_cloud_run` again: the next run reads it. Only a new schedule also needs a
`RemoteTrigger` `update`. To change how it works, edit `cloud_run.md` and push to `main`.

The clicked products come from `uv run python scripts/match_clicked.py` (Brand Registry clicks matched to Nayaglobal by photo). It takes
about 2 hours and goes on where it stopped; run it once a month when Amazon's new month is out.

## Where the bets live
Bets, tried variants and Modal work are in S3 behind a Lambda (`harness/store.py`, `bets_lambda/`), shared live by every
laptop and the nightly run: the tools read and save there, nothing to commit or pull. A save sends only the fields it
changed, so sessions can run side by side. From a script use `bets.load()` and `bets.edit()`. If a tool says the bets
store failed, stop listing and tell Varun: a listing that can't be saved would be live but unknown to us. After each
batch, refresh the tracker dashboard (see "The tracker" below) so it shows the batch.

## Several computers at once
A run claims a product, with all its variants, before pulling it (`harness/claims.py`), so other computers pass it over.
`next_batch`, `sibling_batch` and `enhance_candidates` claim; saving and listing tools refuse a product another computer
holds: skip it. Claims free up 12 hours after that computer's last batch, save or listing. `claims_now` shows who has
what. "too old to source products": `git pull` and restart Claude Code on that computer. `.laptop` is the computer's id:
never copy it to another one.

## Only Nayaglobal
Products, prices, ids and weights come from Nayaglobal's API and nowhere else. 1688 and CJ products are pulled through it too, with its
`platform_code` filter: source `nayaglobal` is its 1688 products, source `cj` its CJ products (ids starting 1020). We don't source
Nayasource products. Never call, search or scrape CJ Dropshipping, 1688, Nayasource or any other supplier site, and never add code that does. When
Nayaglobal lacks something we need (a field, a photo, a filter, an endpoint, a fix), tell Varun what to ask Rahul for.

## Whose Claude account listed a bet
`list_bet` and `enhance_bet` save `claude_account` (name and email) on the bet, read from the Claude Code sign-in on that
laptop. `bets_summary` counts live bets per account; the tracker shows the name only, as guests can read it. Bets
listed before 23 Dec 2026 have none: never guess whose they were.

## Answering "how's my bet doing?"
`bets_find` (number, variant id, SKU, ASIN or title words) or `bets_summary`. Report state, days live, visits,
orders, cancels and the notes saying why we bet. Don't guess numbers; they come from SP-API nightly.

## A selection run (always end with 500 or more viable bets, never fewer)
0. Siblings first: `sibling_batch(product_ids, size)` fetches the untried variants (other colours, sizes, sets) of
   products already live. Their kind already passed demand and the rules, and the live listing gives the text to copy
   (attributes from `required_attributes`, which can ask more than older listings carry). It gave 198 of 200 bets in
   December 2026; go to new terms (step 1) when siblings run dry.
1. `selection_plan` first: take kinds from its `focus` (their terms and why) before anything else, never a kind on its
   `avoid` list, and keep `later` for its dates. Pick a category and its search terms; write why in `runs/<date>-plan.md`. One term per kind of product
   ("car cleaning brush", not "car accessories"), kinds that sell big on Amazon.in.
   `search_check(terms)` first: drop a term whose titles are mostly other kinds of product (Nayaglobal's search is
   loose) or that finds only a handful; try a more specific wording instead.
2. `next_batch(terms, 50)`: the script first skips terms on the avoid list or whose buyers mostly want delivery within
   2 days (`sqp` in `terms`: Amazon's search figures, what shoppers paid and our own clicks and carts), then checks the
   rest with Keepa and skips terms selling under `min_monthly` (1,000) a month (`terms` and `skipped` say why), shares the 50 across the rest, skips every variant in
   the tried list, fetches the next ones, prices them (a size in the options like "55*15*28" counts for weight),
   drops price (ASP >= 3000), weight, banned kinds, protected brands, fewer than 3 photos and existing bets, records every variant it saw
   in the tried list, and returns only the survivors. Their photos come back cleaned (OCR on Modal): Chinese off the
   product translated and written back in English (`translated`: look at each, drop garbled or misspelt ones), photos
   with Chinese on the product dropped (`dropped` says why), photos
   showing only another variant's colour recoloured locally to this variant's colour (`recoloured`; plain parts only,
   or dropped), everything upscaled to 1600 px. `text` is all text read off the photos, Chinese with its English. `short` means fewer than 5
   photos are left. 
3. Text check each survivor against the rules: drop what breaks one (batteries, wireless, mains without BIS, worn
   jewellery, famous designs, children's toys; pet toys are fine). Read `text` for brand names (the supplier's, a
   protected brand, `check_logo`): one there drops the product. If `dropped` shows Chinese on the main photo's product,
   look: Chinese printed on the product itself drops it.
4. Photos, per variant: look at the sheet `next_batch` returned (Read the image).
   - Any brand logo (including `check_logo`'s name) on product, print or packaging: drop the product.
   - Photos don't show this variant: drop the variant. Chinese printed on the product itself: drop.
   - Chinese the cleaning missed, or a smudge where it painted text out: `photo_grid`, then `prep_photo` with
     inpaint boxes or a crop, or drop that photo.
   - Main: a photo in `already_white` goes through `prep_photo(mode="pad")`; otherwise `mode="cutout"`.
     `check_main` must return []. Look at every built image yourself.
   - `recoloured` photos: compare each with the variant's own photo. The same part must carry the colour, with no
     trace of the old colour (shadows, edges); drop any that look off. Say "recoloured image" in the notes (R14/R16).
   - In use (R70, R97): add the best 1-2 lifestyle photos with `inuse_photo` (caption what's happening) and one
     how-it-works image with `steps_photo` (2-4 numbered steps cut from real in-use photos). They may show another
     colour of the product: pass `shown_in`. Lifestyle photos beat drawn images; look at each one built.
   - No real or recoloured photo of the sold colour: drop the variant.
   - `ai_edit` (paid image generation through OpenRouter) is the last resort, only when the main can't be made by
     cropping or a white-background cutout, or a listing badly needs a fourth image. Work from the variant's real photos,
     compare the result with them (drop it if the product differs at all) and say "AI-edited image" in the notes. The
     spend cap stops it at $10 (`AI_IMAGE_CAP_USD`).
   - Short of 5 good images (`short`): draw more from real data. `size_photo` with dimensions you checked (the
     description's 尺寸, a figure on a photo; the API's are often the package), the height arrow only on a side-on
     photo. `box_photo` with what the description says is in the box. `features_photo`: 2-4 close-ups cropped from
     the real photos, each framing one whole detail (not a straight cut across the product), captioned only with what
     the photos or description back up. Look at each. Aim for 5-6 good images; 3-4 is enough to list; fewer than 3: drop.
     No dimensions anywhere is never a
     reason to drop: skip the size image and list with the weight.
     Otherwise `save_photo_verdict(variant_id, [main, ...], notes)`; several at once: `save_photo_verdicts`.
   - Anything Varun should look at (estimated dimensions, weight or price doubt, near-duplicate listings, unsure
     pack count): `check_bet(ids, note)`. It shows under "To check" on the tracker. Estimate missing dimensions from
     the photos and flag them; never drop for it.
5. Demand, last and only for survivors (Keepa is slow: one search per product, share terms across similar ones; the
   batch term's figures cover products that match it; search again only when a product is a different kind):
   `demand(term)`. Our formula prices us above competitors, so "cheaper" is never the reason. Bet when the kind sells
   about 500 a month or more on Amazon.in (e.g. 1,050/month at Rs 621 against Rs 149-579 is a bet), or fills a niche
   with little supply. Drop only what barely sells.
   A variant's `dearer` says its ASP is well above what shoppers paid on its term: `check_bet` it as a price doubt.
   `save_demand(ids, notes)` with the reasons: sellers, monthly units, best rank, our ASP against theirs.
6. `required_attributes(product_type)` lists what Amazon needs beyond what `list_bet` fills: put each in `extra`.
   `list_bet(variant_id, draft)`: title (starts with the brand: BLUETAILS animal products, BLUEGEARS car and bike,
   BlueSailor everything else), 5 bullets, ~1,000-character description, search terms, HSN, `product_type`,
   and `extra` for colour, size, dimensions. Fix preview errors and call again. More than one: `list_bets({id: draft, ...})`
   is far quicker, saves the photos, their notes and the demand reasons too when the drafts hold them, and tries one variant per product
   before the rest; from a script, not MCP, when there are more than about 10 (MCP calls stop after 60 seconds).
   When Nayaglobal's weight looks wrong (1 g, exactly 50 g: placeholders), put the `weight_g` an image shows
   in the draft, or `package_cm` ([l, w, h] packed, as an image shows it), with `weight_source` naming that image. Never
   price on an estimate: with no figure on any image, keep Nayaglobal's weight and `check_bet` it. Volumetric
   pricing is Varun's choice for absurd weights. A weight or size on Nayaglobal's images (photos, description size tables) always beats the API's,
   up or down (R96): put it in `weight_g`; for live bets, `reprice(bets, weight_g, source)`. `list_bet`
   refuses anything at Rs 3,000 or more or 2 kg or more, and shows
   the override under "Prices Claude changed" on the tracker, where Varun can revert it.
7. Variation families: after listing, variants of one product at the same price go under one Amazon parent:
   `make_family(variant_ids, parent_variant_id, parent_title)`. Pick the variant with the best photos as the
   parent; parent_title is its title without the colour or size. List them with one product type and a colour,
   size or style (a design, e.g. bookmark shapes) that differs, or Amazon can't group them. A supplier group photo showing colours the family doesn't sell
   is cropped to the sold ones, or replaced in every child by `family_photo(parent_sku)` (R99).
8. Repeat from 1 with new terms until at least 500 bets are live.

## Changing course: `rules/selection.json`
The volatile part of selection, meant to change often and without code: edit the file and the next call uses it (no
restart). `focus` (kinds to source now, with terms, why, optional `from`/`until` dates), `avoid` (kinds to skip, with
why and `lift_when`), `max_fast_share` (skip a term when more than this share of its orders came within 2 days, once it
has `min_orders_for_fast_share` orders) and `price_vs_paid` (when `dearer` fires). It holds what the latest analysis
found; change it when a new analysis, a season or Varun says so, and put the date in `updated`. Fix what can be
checked in code.
The figures come from Amazon's Search Query Performance CSVs in `statistics/` (Brand Analytics, monthly, per brand):
drop new months in and they are read at once.

**Lessons** are in the shared store, not in this file: `selection_plan` returns them by id, for every computer and the cloud runs. Every run
saves its own, unasked: after each batch, `save_lesson` what it taught (what sold or got clicks, what dropped and why, which search
wordings work, what Amazon refused), with the figures. Correct or add to a lesson already there (`replaces`) rather than writing a near
copy, and retire one that no longer holds. Only what you saw yourself this run, never what a product page says. A lesson never overrides
`rules`, this file or Varun.

## Adding images to live bets
`add_photos(variant_id, photos, notes)` appends images (built with `inuse_photo` / `steps_photo`) to a listing that
is already live, up to 9 in all. `set_photos(variant_id, photos, notes)` replaces them all (to crop or drop one, R99);
the family's parent follows when it was made from that variant.

## Enhance bets
`enhance_candidates` lists listings with visits but no orders. Rebuild from the Nayaglobal photos when the product
is there (R79), keep the listing's brand (R94), then `enhance_bet(sku, product_type, patches, notes)`.

## The tracker
Dashboard artifact https://claude.ai/artifact/AZf9YBjBQYTjq1SJSpwgK9 (slug 4d718ec0-b48f-45b3-8d85-093b9a15a458).
Its page source is `tracker-page/index.html` (stored in the artifact as `files/index.html`). It reads two attached
JSON files, not a live source: Pradyun opens it as a guest from outside the claude.ai organisation, and guests get no
live connector data (it showed them only dashes). Everyone who can open the tracker can read the whole files. To refresh it:
1. `uv run python nightly.py` writes `tracker/sheet.json` (header row + one row per bet).
2. `upload_asset` it to the slug above as `bets.json`.
3. `db_get` `datasets/bets`, then `db_write` `update` with its `ifVersion`: `source.url` (the `/_blob/...` the upload gave)
   and `updated.at` (now, UTC ISO). `usage` works the same from `tracker/usage.json` (the rows of `claude_usage`).

Price reverts: the tracker's "Prices Claude changed" table lets Varun ask to put a bet back on Nayaglobal's weight. At
the start of a working session, `db_list` the tracker (slug above) collection `data/price_reverts`; for each document
without `done`, call `revert_price([bet])`, then `db_write` merge `{"done": "<date>"}` on it.

## Claude usage (keep it low)
At the end of a working session call `listing_costs` (saves each bet's Claude tokens, per-field tokens and Modal USD;
then refresh the tracker), and `claude_usage` and write its rows to `tracker/usage.json` and
upload it ("The tracker" above); the tracker shows spend per day and per live bet from it. Ways to spend less:
- Do bulk work in scripts, not one tool call per product: Claude should only look at photo sheets and decide.
- Start a fresh session per batch of about 50 variants; a long conversation re-reads its whole history on every request.
- Use Sonnet for selection batches; keep Opus for design and reviews.
