# How busy will Melbourne be tomorrow?

One model that forecasts hourly foot traffic at 86 sensors across central Melbourne, up to four weeks ahead, with a demo app to explore it.

**For the next day, its error is 14.5% of foot traffic, about a fifth less than a strong simple rule, the four-week average (18.0%). It beats that rule at all 86 sensors.**

![Error by how far ahead](images/error_by_horizon.png)

## Why it matters

Foot traffic drives staffing, cleaning, deliveries, roadworks and crowd safety. The fair comparison isn't "no forecast", it's what a sensible manager already does: average the same hour on the last four Mondays, Tuesdays and so on. That rule is hard to beat.

## Results

Test period: 1 June to 22 December 2026, 411,007 sensor-hours the model never saw. Error is total miss as a share of total foot traffic (WAPE).

| Days ahead | Four-week average | Model | Error cut (95% interval) |
|---|---|---|---|
| 1 | 18.0% | **14.5%** | 19.6% (15.9 to 22.7) |
| 2 | 18.0% | **15.0%** | 16.8% (13.3 to 20.1) |
| 3 | 18.0% | **15.6%** | 13.4% (9.7 to 16.8) |
| 7 | 18.0% | **16.6%** | 8.1% (4.5 to 11.3) |
| 14 | 19.1% | **17.5%** | 8.4% (6.1 to 10.6) |
| 28 | 20.4% | **18.6%** | 8.9% (6.5 to 11.3) |

- **Busy streets are predictable, the waterfront isn't.** Error is 9% on Elizabeth St at Flinders St, and 62% at Birrarung Marr, a riverside events park.
- **Wet days are the hardest.** With over 2 mm of daytime rain, error rises from 13% to 22%. Using the weather forecast cuts wet-day error by 16% (9 to 23), but barely matters on dry days.
- **Good on average can hide bad days.** The 80% ranges cover 79% of hours overall, but only 69% on wet days and 61% on public holidays.

![Error map](images/error_map.png)

## The data trap

The dataset's notes say quiet hours are recorded as zero. In fact only 143 of 1.6 million rows are zero, and about 149,000 hours are missing, mostly overnight. Many "missing" hours really mean nobody walked past. I fill those with zero, but only if the sensor was working that day and is normally quiet at that hour. The rest stay missing.

## Approach

1. **One LightGBM model per distance**, trained across all sensors on counts scaled by each sensor's recent level.
2. **Weather forecasts as they stood at the time**, not the weather that happened, which would leak the future.
3. **Fixed periods:** train to January 2026, tune on February to May, then retrain on everything before June and test from June.
4. **Leakage test:** replacing all later counts with noise must leave earlier features unchanged, at every distance. It does.
5. **Conformal prediction** for the ranges, and intervals from resampling whole weeks.

## Demo app

![Demo app](images/app.png)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Pick a day and hour to see forecasts on a map, then compare forecast and reality at any sensor. It replays the test period, not live data.

## Run the analysis

```bash
jupyter notebook analysis.ipynb
```

It takes about five minutes on a laptop. The data is included, because the city's API only serves about the last two years. `fetch_data.py` shows how it was downloaded.

## Limitations

- Counts aren't unique people. One person can pass several sensors.
- Under two years of history means most holidays appear only once in training, and the test has just three.
- It assumes yesterday's counts are available each night. A live version would need the city's faster feed.
- There's no events calendar. I think that explains the waterfront errors, but the data here can't prove it.

## Data

- [Pedestrian Counting System](https://data.melbourne.vic.gov.au/explore/dataset/pedestrian-counting-system-monthly-counts-per-hour/), City of Melbourne, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Saved here as a subset of columns; `forecasts.parquet` is derived from it.
- Weather from [Open-Meteo.com](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
