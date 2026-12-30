# Amazon error codes, batch 06 (Journaling and scrapbooking)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | Under review, up to 48 hours | BOOKMARK | unknown. SKU 101000000716800010 (Baby Pink), seen about 17:40 UTC on 28 Dec 2026, still held 17:54 | stopped listing (1 of 10 held, over the 5% limit); cleared by 18:56 UTC; resumed under the new per-product rule | 1 |

Listed: 10 magnetic bookmarks, SKUs 101000000716800001, 03, 05, 07, 08, 10, 11, 14, 15, 18.
Price 514, MRP 617, stock 1 and handling 21 days read back correct on all 10; no other error. At 17:54 UTC 5 had ASINs, 5 not yet.

19:10 UTC: first list_feed (feed 121515020815, 13 listings: 7 A5 notebooks, 6 index tab sets) read back clean: all with ASINs,
price, MRP, stock and handling right, no errors or holds. The call took over 10 minutes to return.
Families accepted: 1010000007168-P514 (10), 1010000513128-P831 (7), 1010000585911-P371 (6). Live: 23.
20:25 UTC: 100521 on 2 new listings: 101000051312800265 (Blush Pink A5 loose-leaf notebook) and 101000080884200001 (Blush Pink
metal feather bookmark). 2 products held, under the stop limit of 3. The first hold was also a pink ("Baby Pink"). Not sending more
of either product. Preflight: Nayaglobal RATE_LIMITED refused 9 drafts (not Amazon); retried later.
Our own gate: the size image's arrowhead reads as "中" on two bookmarks; listed without that image.
20:35 UTC: read-back of 18: both held listings (…800265, …200001) are clear; 0 held.
2026-12-29 02:00 UTC: 6 photo albums (product 1010000494410) showed 100521 after listing; all cleared within 6 h.
02:30 UTC read-back of 523 live listings: 0 holds, 0 errors. list_feed works (262-item feed, no codes); a feed can outlast the 2 h
background limit, and the listings it had saved stay live. Our own gate reads arrowheads and page icons as Chinese (142 refusals):
retried without that image; where it was the main, set aside.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000000723500001 (read-back, 30 Dec 05:17) | held for review: no more of this product or its search term until it clears | 14 |
| 18027 | We believe the main image has text, logo, graphic or watermark which is not permitted for this product type. Please submit a compliant image to lift the suppression. Also refer to Product image requirements. | BOOKMARK | first on 101000057780200010 (read-back, 30 Dec 05:35) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | PLANNER | first on 101000002461000040 (preview, 30 Dec 12:35) | Amazon's message went back to the reviewer for this product and into every later product's hints | 5 |
<!-- /factory -->
