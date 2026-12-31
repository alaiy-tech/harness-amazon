# Amazon error codes, batch 18 (Wall decor)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | Under review, up to 48 hours | STICKER_DECAL listed, shows as PRODUCT | unknown; new ASINs. All 13 butterfly sets (product 1010000298810) held a few minutes after listing, 28 Dec 2026 about 17:20 UTC | stopped listing (13 of 13 held, over the 5% limit); all 13 cleared by 17:55 UTC (about 35 min), types now STICKER_DECAL; resumed with other wall-decor kinds | 13 |

Listed: SKUs 101000029881000001, 02, 06, 07, 08, 10, 11, 12, 13, 16, 17, 19, 21 (last two digits; prefix 1010000298810000).
Price, MRP, stock 1 and handling 21 days read back correct; no other error.
Before these went: weight_g without weight_source was refused by the harness (not Amazon); fixed in the drafts.

## Second hold (28 Dec)
| 100521 | under review | WREATH | new ASINs, again a whole product group | stopped listing (4 of 26 held, 15%); recheck hourly; 9 leaf-bunch drafts (1010000273045) not sent | 4 |
SKUs 101000032817100002-5. Also listed and clean since the first hold: window film x2, hanging plants x3, hanging violets x4 (26 in all).

## Update 28 Dec, after both holds
All held listings cleared. Resumed under the product-based hold rule (c41e73a). Last read-back: 43 live, 0 held, no other
errors, every ASIN, price, MRP, stock and handling right. Families: leaf bunches (P598), violets (P1942), ivy garlands
(P456, P460).
Not sent: 14 more butterfly drafts (same product as the first hold), wreaths and the like.

## 28 Dec about 19:50 UTC: state at stop
43 live, 0 held, no other errors. Last sourcing round (privacy film, marble stickers) kept nothing.
14 butterfly drafts not sent. The user's approval to send 5 first reached this session only as a relay from the parent, and
auto mode blocked that listing call. Needs the user's approval in the session itself or a permission rule.

## 28 Dec, after "Volume first"
70 live. Added: foam 4-packs 6, rose vines 2, picture hook packs 14, patch hooks 2, adhesive hooks 5. Families: foam (P847),
rose vines (P1634). Third hold: 3 picture hook packs (101000033823800010-20PK, 011-20PK, 013-4PK; product 1010000338238) and
1 flower base hook 2-pack (101000032232600023-2PK; product 1010000322326): 2 of 12 products held, under the stop limit, no
other errors. No more of those or like them: 15 screw pad 2-packs (1010000581267) reviewed but not sent.
Also not sent: 14 butterfly drafts (need the user's approval in the session).
- 18448 (warning: material, recommended_uses_for_product missing) on foam tiles and stickers: added to the live ones; the factory now fills in the use, reviewers the material.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000047564900012 (read-back, 29 Dec 20:40) | held for review: no more of this product or its search term until it clears | 26 |
| 18146 | Trademark misuse | PRODUCT | first on 101000047564900012 (read-back, 29 Dec 21:02) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 90244 | We can't accept the count that you entered for Unit Count. To fix this, select an approved value from the list for your product category and resubmit. | WALLPAPER | first on 101000000170400011 (preview, 30 Dec 03:21) | Amazon's message went back to the reviewer for this product and into every later product's hints | 3 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | STICKER_DECAL | first on 101000030114800020 (preview, 30 Dec 22:57) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
<!-- /factory -->
