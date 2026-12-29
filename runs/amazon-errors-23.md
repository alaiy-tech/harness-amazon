# Amazon error codes, batch 23 (Kitchen gadgets)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | 'Item Width Unit' is required but missing (item_length_width_thickness) | TRIVET | draft left the dimension out because no thickness was known (preview only, nothing went live) | review brief + code pre-send check (required_attributes dimension missing = not sent); dropped 101000049757000002, ice mould 01-03 (drafted before the check) | 2 preview |
| 100521 | Under review, up to 48 hours | PAPER_CLIP_CLAMP (food bag clips, product 1010000021068) | unknown. All 9 clips sent were held within minutes (SKUs 10100000210680000 + 1, 2, 3, 4, 5, 6, 8; ...012; ...014), 28 Dec 2026 about 18:50 UTC | STOPPED listing: 9 of 38 held, over the 5% limit. Nothing like the clips to be sent | 9 |

Live at the stop: 38 (29 clear with no errors: brush 2, air fryer liners 4, spatulas 9, ice moulds 5, rolling pins 9; 9 clips held).
Harness refusal, not Amazon: clip 101000002106800011, "Chinese text in the images or the listing" (not sent).
90220: none since the shared attribute check (d38eccd) and no live listing was ever affected.

Update 19:00 UTC 28 Dec: all 9 clip holds cleared (0 of 38 held). Resumed under the new product-based hold rule (c41e73a); no more clips or similar. 6 hand rollers (ROLLING_PIN) sent: 44 live.

19:32 UTC 28 Dec: 47 live. Since the last entry: wooden roller 101000047743600001 (ROLLING_PIN) held and cleared; 2 sink strainers (DRAIN_STRAINER, product 1010000467989) held now (1 product, under the 3-product limit). No more strainers. No other codes.

21:01 UTC 28 Dec: 203 live. 100521 on 4 MEASURING_CUP listings of one product (1010000496917: measuring spoons/cups on steel
handles). One product held, under the 3-product limit. No more of it or other measuring spoons/cups. Earlier holds cleared.
Other refusals by the harness, none sent: Chinese read on an image (mostly OCR misreads; that image dropped), over the price
cap (6 two-packs), 90220 is_dishwasher_safe on 2 FOOD_STRAINER (added, then accepted). Amazon answered 429 QuotaExceeded on
a hold check (rerun with backoff).

03:28 to 04:30 UTC 29 Dec: 254 live (33 products), hold check clean: 0 held, 0 problems. All earlier 100521 holds cleared.
Fixed: 90220 size on 5 spoon rests (added, accepted); 90244, "Default" refused as merchant_shipping_group on one spoon
(field left out, accepted). Never put that field in a draft. 8 basting brushes (product 1010000389627) refused by the
harness: SKU already on Amazon, so not overwritten.
