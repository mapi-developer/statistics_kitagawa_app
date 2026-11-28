# Hungary health convergence: Kitagawa decomposition

A small [Flet](https://flet.dev) desktop app. It measures whether Hungary's mortality
profile converges towards another European country between **2011** and **2019**, and
uses a Kitagawa decomposition to show which causes of death drive the change.

## Data

Eurostat dataset [`hlth_cd_asdr2`](https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_asdr2/default/table):
age-standardised death rates per 100 000, both sexes, all ages, national level.
For each country it downloads 14 rates for both years: the all-cause total plus 13
Level 1 causes (ICD-10 chapters, listed in `kitagawa/data.py → CAUSES`).

The app downloads the data on first start through the Eurostat JSON-stat API and
caches it in `data/hlth_cd_asdr2.json`. The **Re-download data** button refreshes it.
The comparator list contains only the countries that have all 14 rates, all positive, for both years.
A zero rate would make the ratio undefined, which excludes Liechtenstein.

## Method

| Symbol | Formula | Meaning |
|---|---|---|
| V₀, V₁ | Investigated / Comparator | mortality-rate ratio Hungary / comparator |
| k | V₁ − V₀ | convergence (negative = Hungary catching up) |
| Kp | ½ (w₀ + w₁) · k | contribution of a cause |
| Kpp | ½ (w₁ − w₀) · (V₀ + V₁) | composition effect of a cause |

Here w = Comparator / ΣComparator is the cause's share of the comparator's mortality.
The all-cause ratio is computed from the sum of the 13 causes, so
**V₁ − V₀ = ΣKp + ΣKpp** holds exactly. For reference, the app also shows the ratio
based on Eurostat's own all-cause rate.

## Setup (Windows, PowerShell)

```powershell
python -m venv .venv            # or: uv venv .venv --python 3.11
.venv\Scripts\Activate.ps1
pip install -r requirements.txt # or: uv pip install -r requirements.txt
python main.py
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`. Requires Python 3.10+.

## Project structure

```
main.py                    Flet GUI + written interpretation (Hungary vs Czechia)
kitagawa/
  data.py                  Eurostat download, cache, JSON-stat parsing, cause list
  decomposition.py         V, k, Kp, Kpp and the totals
  chart.py                 waterfall chart (matplotlib → PNG shown in Flet)
data/hlth_cd_asdr2.json    cached Eurostat response
```

## Hand-in file

`submission.txt` contains all source files in one text file. To rebuild it after
changing the code, run:

```powershell
Get-Content main.py, kitagawa\data.py, kitagawa\decomposition.py, kitagawa\chart.py | Set-Content -Encoding utf8 submission.txt
```

## Data caveat

Eurostat flags Hungary's 2011–2013 values with `d` (*definition differs*).
Hungary's all-cause rate jumps from 1292 (2012) to 1430 (2013), and this break
drives much of the measured 2011→2019 "divergence", especially in circulatory
diseases. See the interpretation in `main.py`.
