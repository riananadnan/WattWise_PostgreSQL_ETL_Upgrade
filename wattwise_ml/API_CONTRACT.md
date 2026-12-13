# WattWise ML: API contract (for the Node backend and React frontend)

Base URL (local): `http://localhost:8000`. Interactive docs: `http://localhost:8000/docs`.
Full machine-readable schema: `openapi.json` (give this to your AI).
All requests and responses are JSON. Bad input returns **HTTP 422** with a readable message in `detail`. Show it in the form.

The same calls also work with no server: `python cli.py bill|daily --json request.json` or `python cli.py like ...` (see `examples/node_offline_cli.js`).

---

## The screens

(v3.2: the weekly forecast was removed. Daily already covers 7 and 30 days ahead, and the weekly next-week forecast only tied with "same as last week".)

| Screen | When | Endpoint | ML? |
|---|---|---|---|
| 1. **Monthly bill** (first screen) | New user, only has bills | `POST /bill` | No: real bill and carbon maths |
| 2. **Daily forecast** | User has 7-28 days of daily kWh | `POST /forecast/daily` | Yes |
| 1b. **Homes like yours** (under the bill) | Same bills + month of last bill + AC yes/no | `POST /homes-like-yours` | No: matching on simulated Pune homes |

Helpers: `GET /health` returns `{"status":"ok"}`. `GET /meta` returns dropdown values (home types, appliance types, "when" options), the tariff and the carbon factor.
Old contract: `POST /predict` (v1/v2 body with `lag_kwh_last_7_days`) still works but is deprecated. Move to `/forecast/daily`.

---

## 1. `POST /bill`: first screen

**Input**
| Field | Required | Meaning |
|---|---|---|
| `monthly_units` | yes | Units (kWh) from recent bills, **oldest first**, 1-12 values |
| `has_smart_meter` | no | `true` if the home is billed with a ToD/smart meter |

**Output (main parts)**
| Field | Show as |
|---|---|
| `last_month.bill.total_rs` | "Your last bill (energy + wheeling + fixed): Rs X" |
| `last_month.bill.breakdown.slabs[]` | Slab table: slab, units, rate, Rs |
| `last_month.carbon.kg_co2` | "Your carbon footprint last month: X kg CO2" |
| `slab_status.each_unit_cut_saves_rs` | "Every unit you cut saves Rs X" |
| `history[]` | Small chart of past months (units, Rs, kg CO2) |
| `simple_projection` | Labelled "simple estimate, not a forecast" |
| `last_month.expected_savings_if_tips_followed.message` | The 4-7% line, with "based on published studies" |
| `next_step` | Call to action: "add daily readings" |

## 2. `POST /forecast/daily`

**Input**
| Field | Required | Meaning |
|---|---|---|
| `daily_kwh` | yes* | kWh per day, **oldest first**, last value = most recent day. 7-28 values (more days = narrower range) |
| `daily_meter_readings` | yes* | *OR* the meter reading each day (cumulative, 8-29 values). We take the differences. |
| `last_reading_date` | no | `YYYY-MM-DD` of the last value. Default: yesterday |
| `home_type` | no | `1bhk` / `2bhk` / `3bhk` / `villa` (default `2bhk`). Picks the "similar homes" group |
| `has_smart_meter` | no | Changes whether shifting use to 9am-5pm saves money |
| `appliances` | no | Optional list, see below. Makes tips name a specific appliance |
| `peer_mean_kwh`, `evening_share`, `baseload_kw` | no | Only if the backend has better numbers (see CONTEXT.md) |

**Output**
| Field | Meaning / show as |
|---|---|
| `forecast.next_day.kwh` + `range_80pct` | "Tomorrow: 10.2 kWh (likely 8.4-12.3)" |
| `forecast.next_7_days.kwh` + `range_80pct` | Next week total |
| `forecast.next_30_days.kwh` + `range_80pct` | Next month total, which the bill is based on |
| `forecast.*.kg_co2` | Carbon for each period |
| `bill.estimated_bill_rs`, `bill.current_slab`, `bill.marginal_rate_rs_per_kwh`, `bill.breakdown` | Next month's bill |
| `carbon.kg_co2` | Next month's carbon footprint |
| `recommendation.title` + `.message` | The tip (already includes Rs and kg CO2) |
| `recommendation.saving_rs_per_month`, `.saving_kg_co2_per_month` | Big numbers on the tip card |
| `recommendation.action` | One of 4 fixed strings, use it for an icon |
| `expected_savings_if_tips_followed` | The 4-7% line |
| `peer_group.you_vs_peers_pct` | "You use 38% more than similar homes" |
| `appliance_breakdown` | Only if appliances were sent. Pie/bar chart, labelled "estimate from your inputs" |
| `input_summary.low_history` | `true` if under 14 days. Show "forecast gets sharper with more days" |
| `inputs_defaulted` | Which fields we filled in ourselves (for debugging) |
| `notes` | Footnote text |

## 3. `POST /homes-like-yours`: add-on to the monthly bill screen

Send the same bill units as `/bill`, plus two optional answers. Show the result under the bill.

```json
{"monthly_units": [140, 150, 210], "last_bill_month": 4, "has_ac": true, "has_smart_meter": false}
```
- `monthly_units`: 1-12 bills, oldest first (required)
- `last_bill_month`: 1-12, calendar month of the LAST bill (default: last month)
- `has_ac`: true / false / leave out if unknown (knowing it makes the match much closer)

Response (full example: `examples/sample_responses/homes_like_yours.json`):
- `data_label`: **show on screen** ("Based on SIMULATED Pune homes ... not a forecast from your own data")
- `matched`: `{homes: 5, with_ac, how_close_pct}`
- `typical_day` and `typical_day_peak_month`: `{month, hourly_watts[24], peak_hour, peak_watts, night_watts_1_to_5am, evening_share_6_to_10pm}`. Good for a 24-hour bar or line chart.
- `year_outlook`: 12 rows `{month, units, bill_rs, slab, kg_co2, source}`. `source` is `"your bill"` or `"homes like yours (simulated)"`, so style them differently (e.g. solid vs hatched bars).
- `year_summary`: `{units, bill_rs, kg_co2, highest_month, highest_month_units, highest_month_slab}`
- `how_good_is_this`, `inputs_defaulted` (may include a warning if the user's use is outside the simulated range)

## Appliance item (optional, any forecast call)

```json
{"type": "ac_1_5_ton", "count": 1, "hours_per_day": 4, "when": "evening", "star_rating": 5}
```
- `type` comes from `/meta` → `appliance_types`. `when` is one of morning, day, evening, night, all_day. For all_day items (the fridge), leave `hours_per_day` empty.
- Optional, most accurate first: `rated_watts` (label watts), `label_kwh_per_year` (the "kWh/year" printed on the BEE star label; AC and fridge only, see `/meta` → `appliance_label_kwh_types`), `star_rating` 1-5 (AC, fridge, ceiling fan only, see `/meta` → `appliance_star_types`; other types → 422). With none of these, ACs and fridges are assumed 3-star.
- Each `appliance_breakdown.items[]` row now also has `basis` (e.g. "BEE 5-star", "typical (assumed 3-star)") and `star_rating`. The website shows it as "· 5★".

## `recommendation.action` values

| Value | Icon idea |
|---|---|
| `reduce_load_general` | down arrow / scissors |
| `shift_evening_to_midday` | sun |
| `appliance_efficiency_tip` | plug |
| `no_action` | tick |

---

## Example (daily, minimal)

Request:
```json
{"daily_kwh": [9.1, 8.7, 10.2, 9.8, 11.0, 10.5, 9.9], "home_type": "2bhk"}
```
A full example response is in `examples/sample_responses/daily_full.json`.
