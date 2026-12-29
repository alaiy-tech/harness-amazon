# Amazon errors, batch 08 (Korean-style totes and satin bags)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|

First group (28 Dec, ~20:30 UTC): 10 knit wrist bags listed (HANDBAG), read back clean (price = ASP, no issues, no holds).

Not Amazon: Nayaglobal and Amazon reads are rate-limited (429 / RATE_LIMITED) with many sessions running; a listing call
that hits it returns an error and is sent again. Nothing goes live half-saved.

29 Dec, at 88 live listings (21 products): 0 holds (100521), 0 Amazon error codes, 0 listings with an ERROR issue on read-back.
- Warning 18448 (handbag_silhouette missing) on the first listings: fixed by sending handbag_silhouette with every draft.
- Refusals before sending: price over the Rs 3,000 cap (031818); "Chinese text" OCR misreads fixed by redrawing or dropping the image.

29 Dec, at 113 live listings (27 products):
- 100521 HOLD (1 listing, 1 product): 101000003354600003, B0HY5B4LZT, knitted zigzag wrist tote (product 1010000033546).
  Nothing more of it or of similar knit wrist totes is sent. Its 6 sibling variants show no hold. No other error codes.

29 Dec, paused at 139 live listings (33 products): the 100521 hold on 101000003354600003 has cleared on read-back.
No Amazon error codes and no ERROR issues. 133 with ASIN, 45 buyable, 6 still without ASIN.
Lessons (shared store was full at 60): sewn slogan/brand labels are the main drop on corduroy and canvas totes (one
MUMEI label dropped 60 variants); HANDBAG preview needs handbag_silhouette and structured capacity, inner, outer and
size_info; OCR reads a size image's height arrowhead as Chinese (draw width only, or resample).

29 Dec ~04:50 UTC: 225 live by send results (last full read-back at 139). No new Amazon error codes at send, no new holds.
Refusals fixed before sending: 90220 closure / inner / outer / capacity / item_dimensions missing on HANDBAG (add to every
draft); 90244 if a draft carries merchant_shipping_group; "Chinese text" on striped/printed fabric is an OCR misread
(resample clears most). Broken multi-panel lifestyle shots from the supplier's description set: crop to the top panel.
