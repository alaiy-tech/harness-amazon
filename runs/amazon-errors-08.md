# Amazon errors, batch 08 (Korean-style totes and satin bags)
| code | message | product type | cause | fix | count |
|---|---|---|---|---|---|

First group (28 Dec, ~20:30 UTC): 10 knit wrist bags listed (HANDBAG), read back clean (price = ASP, no issues, no holds).

Not Amazon: Nayaglobal and Amazon reads are rate-limited (429 / RATE_LIMITED) with many sessions running; a listing call
that hits it returns an error and is sent again. Nothing goes live half-saved.
