# Amazon error codes, batch 14 (Bike and cycle accessories)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | externally_assigned_product_identifier (preview only) | VEHICLE_BAG, CADDY, SPORTING_GOODS, AUTO_ACCESSORY, BICYCLE_BELL and more | BLUEGEARS has no barcode exemption for these types | bike bags listed as BlueSailor ("bags" per the rules); other types use BLUEGEARS where preview accepts it, else BlueSailor, flagged | 4+ preview |

## Log (28 Dec 2026, UTC)
- 21:0x first 5 live: top tube bags 1010000019453 (BlueSailor, VEHICLE_BAG). 1 not sent: Nayaglobal rate limit, to retry.

As of 21:10 UTC 28 Dec: 25 listings live (top tube bags, chain cleaners, seat covers), no holds (100521) and no other error codes on sends.
Held by us (not by Amazon): 28 grip drafts, waiting for the brand decision.
