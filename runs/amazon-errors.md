# Amazon error codes (preview, put, read-back)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|
| 90220 | 'Item Height Unit' is required but missing (also special_size_type) | APRON, PET_APPAREL | draft lacked item_dimensions with all three values, and special_size_type | pre-send check in listit.py; reviewer drops the product if no real dimension | 3 preview |
