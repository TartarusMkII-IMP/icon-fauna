# PRUNplanner API map

A map for agents: what Prosperous Universe data the PRUNplanner API offers, and where to find it.
Read this before using the API.

- **Base address:** `https://api.prunplanner.org`
- **Official documentation:** <https://api.prunplanner.org/docs>. The same list for programs, with every field
  and type, is at <https://api.prunplanner.org/schema/> (173 KB, so search it instead of reading it all).
- **Source code:** <https://github.com/PRUNplanner/backend>
- **Where its data comes from:** game data comes from FIO. Plans come from PRUNplanner's own users.
- **Checked:** 2027-01-02. If an answer does not match this map, the official documentation wins; then
  correct this file.

How each line was checked: **tried** = requested on that date. **docs** = from the official documentation or
the source code only, not tried.

## Which address answers which question

| I want to know | Use | Notes |
|---|---|---|
| Price, supply and demand now | `GET /data/exchanges/` | Every item on every exchange in one request |
| 7-day and 30-day average price | `GET /data/exchanges/` | `vwap_7d`, `vwap_30d` |
| What rose or fell this week | `GET /data/market/summary/` | `change_pct`: the 7-day average against the 30-day one |
| How the whole market is doing | `GET /data/market/summary/` | 90-day index: all, per exchange, per sector |
| Price history of one item | `GET /data/cxpc/{ticker}/{exchange}/` | Daily, back to 2023 for RAT on IC1 |
| Recent daily prices of all items | `GET /data/cxpc/daily/?days=7&exchange=IC1` | Never loop over tickers for this |
| A short price line for a small graph | `GET /data/cxpc/spark/{exchange}/` | Up to 90 days |
| How an item is made, and how long it takes | `GET /data/recipes/` | Search `outputs` for the ticker |
| What an item is used for in production | `GET /data/recipes/` | Search `inputs` for the ticker |
| What a building costs, and its workers | `GET /data/buildings/` | |
| Weight, volume and category of an item | `GET /data/materials/` | For names, use `data/materials.csv` |
| Facts about one planet | `GET /data/planets/{name or id}/` | Resources, fertility, plots, fees, programs |
| Which planets have a resource | `POST /data/planets/search/` | The planet must have all resources listed |
| Population, happiness, jobs on a planet | `GET /data/planet/{id}/popr/` | |
| What players plan to build on a planet | `GET /analytics/planet_insights/{id}/` | Plans, not real buildings |
| How much of each item players plan to make | `GET /analytics/planning_insights/materials/` | Plans, not real production |

**Not in this API:** real production and consumption, how much the workforce eats and uses, contracts, local
market ads, companies and corporations. No address for these was found.

## Every open address

No key is needed. Sizes are the compressed download. "Saved for" is how long the server hands out the same
saved answer, so asking more often gains nothing.

### Prices

| Address | One row is | Main fields | Size | Saved for | Limit per minute | Checked |
|---|---|---|---|---|---|---|
| `GET /data/exchanges/` | item + exchange (1,850) | `ticker`, `exchange_code`, `ticker_id`, `ask`, `bid`, `supply`, `demand`, `vwap_daily/_7d/_30d`, `traded_daily`, `sum_traded_7d/_30d`, `avg_traded_7d/_30d`, `exchange_status` | 97 KB | 5 min | none stated | tried |
| `GET /data/exchanges/csv/` | the same, as a CSV table | the same | 81 KB | 5 min | none stated | tried |
| `GET /data/market/summary/` | one object; `materials` has a row per item traded in 30 days | `turnover_daily`, `index`, `sectors`; per item `vwap_7d`, `vwap_30d`, `change_pct`, `units_7d`, `turnover_7d`, `turnover_30d`, `spark` (15 days), `is_flat` | 34 KB | 15 min | none stated | tried |
| `GET /data/cxpc/daily/` | item + exchange + day, inside `rows` | `open_p`, `close_p`, `high_p`, `low_p`, `volume`, `traded`, `date_epoch` | 6 KB for 2 days of IC1 | 15 min | 30, shared with the CSV | tried |
| `GET /data/cxpc/daily/csv/` | the same, as a CSV table | the same | 2 KB for 1 day of IC1 | 15 min | 30, shared with the JSON | tried |
| `GET /data/cxpc/{ticker}/{exchange}/` | day, newest first | the same | 25 KB for RAT | 15 min | 120, shared with the next row | tried |
| `GET /data/cxpc/{ticker}/` | exchange + day | the same | 91 KB for RAT | 15 min | 120, shared with the row above | tried |
| `GET /data/cxpc/spark/{exchange}/` | `series`: ticker, then a list of prices, oldest first | `days`, `exchange`, `series` | 18 KB | 15 min | 300 | tried |

Options:
- `daily`: either `days=N`, or `since=YYYY-MM-DD` with an optional `until`. At most 31 days with `exchange`, 7
  without. The `since` and `until` days are both included. `days=7` counts today, so it gives only 6 complete days.
- `spark`: `days` (1 to 90, normally 30), `metric` (`vwap_daily` or `vwap_7d`), `tickers` (separated by commas,
  at most 50).

### Items, recipes and buildings

| Address | One row is | Main fields | Size | Saved for | Checked |
|---|---|---|---|---|---|
| `GET /data/materials/` | item (370) | `ticker`, `name`, `category_name`, `weight`, `volume` | 17 KB | 1 day | tried |
| `GET /data/recipes/` | recipe (404) | `building_ticker`, `inputs`, `outputs` (each `material_ticker` + `material_amount`), `time_ms`, `recipe_id` | 13 KB | 1 day | tried |
| `GET /data/buildings/` | building (88) | `building_ticker`, `building_type`, `expertise`, `costs`, `area_cost`, workers (`pioneers` to `scientists`), `habitations` | 3 KB | 1 day | tried |

### Planets

| Address | One row is | Main fields | Size | Saved for | Limit per minute | Checked |
|---|---|---|---|---|---|---|
| `GET /data/planet/{id}/` | one planet (id only) | `planet_name`, `resources`, `fertility`, `gravity`, `pressure`, `temperature`, `faction_code`, `plots_total`, `plots_used`, `production_fees`, `cogc_programs`, `active_cogc_program_type`, `has_localmarket` and similar | 1 KB | 3 h | none stated | tried |
| `GET /data/planets/{search_term}/` | a list of matching planets (name or id, at least 3 letters) | the same | 1 KB | 3 h | 30, shared with search | tried |
| `POST /data/planets/search/` | matching planet | the same | 2 KB for 3 planets | 3 h | 30, shared with the row above | tried |
| `POST /data/planets/multiple/` | planet, for a list of up to 200 ids: `["UV-351a"]` | the same | 1 KB for 1 planet | 3 h | none stated | tried |
| `GET /data/planets/search-index/` | every planet (4,576), fewer fields | as above, without `faction_code`, with `gravity_type` and similar | 300 KB (3.7 MB unpacked) | 3 h | 10, shared with the next row | tried |
| `GET /data/planets/` | every planet, all fields | the same as one planet | large, not tried | 3 h | 10, shared with the row above | docs |
| `GET /data/planet/{id}/popr/` | latest population report | per worker type: `next_population_`, `population_difference_`, `unemployment_rate_`, `open_jobs_`, `average_happiness_`, `free_`; also `need_fulfillment_` | 0.5 KB | 3 h | none stated | tried |
| `POST /data/planets/popr/` | the same, for a list of up to 200 ids | the same | 0.5 KB for 1 planet | 3 h | none stated | tried |

`POST` here only asks a question; it changes nothing. `search` needs all 16 of these fields, sent as JSON:

| Field | Value | What it does |
|---|---|---|
| `materials` | list of tickers, or `[]` | The planet must have all of them |
| `cogc_programs` | list, or `[]` | The planet must be running one of them now. `ADVERTISING_` + an expertise from `buildings`, or `WORKFORCE_PIONEERS` (`_SETTLERS`, `_TECHNICIANS`, `_ENGINEERS`, `_SCIENTISTS`) |
| `must_be_fertile` | `true` / `false` | `true`: only planets that can be farmed |
| `environment_rocky`, `environment_gaseous` | `true` / `false` | One `true`: only that kind. Both the same: every planet |
| `environment_low_gravity`, `environment_high_gravity`, `environment_low_pressure`, `environment_high_pressure`, `environment_low_temperature`, `environment_high_temperature` | `true` / `false` | Normal is always included; `true` adds the low or high planets |
| `must_have_localmarket`, `must_have_chamberofcommerce`, `must_have_warehouse`, `must_have_administrationcenter`, `must_have_shipyard` | `true` / `false` | `true`: only planets that have it |

In the answers, `surface: true` means rocky and `false` means gaseous. In `search-index`, `gravity_type`,
`pressure_type` and `temperature_type` are `LOW`, `NORMAL` or `HIGH`.

### What players are planning

| Address | One row is | Main fields | Size | Saved for | Checked |
|---|---|---|---|---|---|
| `GET /analytics/planning_insights/materials/` | item (347) | a list without field names: `[ticker, made per day, used per day, difference]` | 6 KB | 3 h | tried |
| `GET /analytics/planet_insights/{id}/` | one planet | `total_plans_analyzed`, `total_users`, and in `insights_data`: `buildings`, `experts`, `recipe_distribution` | 2 KB | not saved | tried |

- The first one adds up empires changed in the last 30 days.
- The second answers `"status": "below_threshold"` with no data when a planet has under 15 plans or 10 users.

## Easy mistakes

- **`volume` is money, `traded` is units** in every `cxpc` address. `volume / traded` is the day's average price.
- **Plans are not production.** Planned RAT was 555,000 a day, against 480,000 really made in December 2026
  according to raylu's statistics. Across items, plans were typically about 27% higher.
- **Plans do not count fuel or construction.** SF shows 0 used, and BSE is far too low.
- **Tickers must be in capitals.** `rat`, like an unknown ticker, answers `200` with an empty list, not an error.
- **Times** are milliseconds since 1970 in UTC (`date_epoch`, `time_ms`). Today's row is not complete yet.
- **`0` means "none" in `exchanges`**, not a price of zero: no one is selling (`ask`), no one is buying (`bid`), or
  there is no known trade (`vwap_...`). Never show it as a price. In `spark`, no trades is `null`.
- **`exchange_status` is about trades, not about what you can buy.** `ACTIVE`: traded in the last 7 days.
  `INACTIVE`: not traded in that time. `STALE`: the row is more than 2 days old. An `INACTIVE` item can still have
  sellers, so check `ask` and `supply` instead.
- **`sum_traded_7d` and `avg_traded_7d` are not clean 7-day numbers.** They cover today, which is not complete, and
  the 7 days before it: up to 8 dates. The average is per day that has data, so days without trades can be
  left out, which makes a rarely traded item look busier than it is. The 30-day ones work the same way, with up
  to 31 dates. For a true daily average, add up `traded` of the complete days in `cxpc` and divide by the number
  of days.
- **A `vwap_...` price can be old.** If nothing was traded in the period, `exchanges` repeats the last known price.
  Check `traded_daily` or `sum_traded_...` before calling it recent.
- **`UNIVERSE`** is a made-up exchange for all exchanges together. It has averages and trades, but its `ask`,
  `bid`, `supply` and `demand` are `0`. Leave it out when listing real exchanges.
- **CI2 and NC2** are in the source code, but were not in the answers on the day of the check.
- **`RIG`, `EXT` and `COL`** each have a recipe without outputs. What they extract depends on the planet:
  see `daily_extraction` in its `resources`.
- **`fertility` of `-1`** means nothing can be farmed there. Other negative numbers can still be farmed.
- **Names** are in the game's internal form (`antennaArray`). `data/materials.csv` stays the source for names.
- **Order matters in the address:** `/data/planet/` is for one id, `/data/planets/` is for searching and lists.

## Using it politely

- Download on a timer, save a copy, and answer members from that copy. Never make one request per member.
- Use one big request instead of many small ones (`exchanges`, `cxpc/daily`).
- Send the `ETag` of the last answer back as `If-None-Match`. If nothing changed, the answer is an empty `304`
  (tried on `recipes`).
- If the answer is `429` (too many requests) or an error, keep the old copy and wait for the next round.
- Do not put names, email addresses or server details in the request.

## Leave these alone

| Address | Why |
|---|---|
| `GET /data/stream/` | A live feed of every order, with company names: 1.6 MB in under a minute. Far more than Fauna needs |
| `/data/storage/...`, `/planning/...`, `/user/...` | They need a key, and a key gives full access to a player's account. Fauna must not hold one. (Viewing one shared plan, `GET /planning/shared/{id}/`, needs no key; not tried) |
| `/data/ingest/...`, `/client-errors/` | For PRUNplanner's own systems |
