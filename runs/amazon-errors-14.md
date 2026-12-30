# Amazon error codes, batch 14 (Bike and cycle accessories)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 8560 | externally_assigned_product_identifier (preview only) | VEHICLE_BAG, CADDY, SPORTING_GOODS, AUTO_ACCESSORY, BICYCLE_BELL and more | BLUEGEARS has no barcode exemption for these types | bike bags listed as BlueSailor ("bags" per the rules); other types use BLUEGEARS where preview accepts it, else BlueSailor, flagged | 4+ preview |

## Log (28 Dec 2026, UTC)
- 21:0x first 5 live: top tube bags 1010000019453 (BlueSailor, VEHICLE_BAG). 1 not sent: Nayaglobal rate limit, to retry.

As of 21:10 UTC 28 Dec: 25 listings live (top tube bags, chain cleaners, seat covers), no holds (100521) and no other error codes on sends.
Held by us (not by Amazon): 28 grip drafts, waiting for the brand decision.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90248 | Based on the data from 'size_class, as5', the field 'Headwear Size To Range' for the attribute 'Headwear Size' is not allowed. Expected at most '0' of field 'Headwear Size To Range' for attribute 'Headwear Size'. | HAT | first on 101000026648500002 (preview, 29 Dec 23:05) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 90004205 | Based on the data from '[headwear_size#?.size_class, headwear_size#?.size_system, age_range_description.value, target_gender.value]', the 'one_size' on the field '"size"' for the attribute 'Headwear Size'  is not a valid value. Please provide a valid value. | HAT | first on 101000026648500002 (preview, 29 Dec 23:07) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 99022 | Based on the data from 'uk_footwear_size_system', the field 'Footwear Width' for the attribute 'Footwear Size' does not have enough values. The required minimum is '1' value(s). Please provide a valid value. | SHOES | first on 101000024715700008 (preview, 30 Dec 00:32) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 90004205 | Based on the data from '[footwear_size#?.size_system, footwear_size#?.age_group, target_gender.value, footwear_size#?.size_class]', the 's' on the field '"size"' for the attribute 'Footwear Size'  is not a valid value. Please provide a valid value. | SHOES | first on 101000024715700008 (preview, 30 Dec 00:32) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | SHOES | first on 101000078977500005 (preview, 30 Dec 00:37) | Amazon's message went back to the reviewer for this product and into every later product's hints | 2 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | ADHESIVE_TAPES | first on 101000052415700001 (preview, 30 Dec 01:24) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | SPORT_ACTIVITY_GLOVE | first on 101000082963900018 (preview, 30 Dec 01:43) | Amazon's message went back to the reviewer for this product and into every later product's hints | 2 |
| 8560 | Your product details aren't complete enough to find a matching ASIN or create a new one. To fix this, verify your product identifiers (UPCs should have 12 digits, EANs 13 digits, and ISBNs 10 digits) are correct and include all required product information. You can then either search for your ASIN a | GLOVES | first on 101000083020700001 (preview, 30 Dec 01:56) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
<!-- /factory -->
