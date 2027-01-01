# Amazon error codes, batch 27 (Adult hats and sun hats)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|

No Amazon error codes or 100521 holds so far (28 Dec 2026, about 21:25 UTC): 26 live, the first 10 read back with ASINs, price, MRP, stock and handling right.

## Not from Amazon
- Nayaglobal RATE_LIMITED for minutes at a time (20 sessions share it). Reads retry and wait; one product read per send.
- Hats dropped before review by the Rs 3,000 cap: Nayaglobal's package size makes a soft hat weigh 1.2-1.5 kg by volume against
  60-70 g actual (products 1010000826677, 1010000834819, 1010000841896). Not overridden: no weight or size figure was checked.

<!-- factory -->
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90248 | Based on the data from 'size_class, as5', the field 'Headwear Size To Range' for the attribute 'Headwear Size' is not allowed. Expected at most '0' of field 'Headwear Size To Range' for attribute 'Headwear Size'. | HAT | first on 101000082922500001 (preview, 29 Dec 21:00) | Amazon's message went back to the reviewer for this product and into every later product's hints | 2 |
| 90004205 | Based on the data from '[headwear_size#?.size_class, headwear_size#?.size_system, age_range_description.value, target_gender.value]', the 'one_size' on the field '"size"' for the attribute 'Headwear Size'  is not a valid value. Please provide a valid value. | HAT | first on 101000023082900001 (preview, 29 Dec 21:11) | Amazon's message went back to the reviewer for this product and into every later product's hints | 7 |
| 100521 | We are reviewing this listing to determine if any additional information is required. Please allow up to 48 hours for this process to complete. You will be notified here if your action is needed, otherwise the listing will be published. | PRODUCT | first on 101000082973500001 (read-back, 30 Dec 16:10) | held for review: no more of this product or its search term until it clears | 4 |
| 90244 | We can't accept the dome that you entered for Hat Form Type. To fix this, select an approved value from the list for your product category and resubmit. | HAT | first on 101000082754400004 (preview, 31 Dec 20:41) | Amazon's message went back to the reviewer for this product and into every later product's hints | 1 |
<!-- /factory -->
