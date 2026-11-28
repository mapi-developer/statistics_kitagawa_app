"""Download and cache Eurostat age-standardised death rates (dataset hlth_cd_asdr2).

Rates are per 100 000 inhabitants, both sexes, all ages, national level.
The result is a nested dict:  rates[geo][cause_code][year] -> float
"""

import json
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

BASE_YEAR, REF_YEAR = "2011", "2019"
INVESTIGATED = "HU"

API_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_cd_asdr2"
CACHE_FILE = Path(__file__).resolve().parent.parent / "data" / "hlth_cd_asdr2.json"

# All-cause total. Eurostat reports it under "A-R_V-Y" in some years and
# "TOTAL" in others, so both codes are downloaded and merged into ALL_CAUSES.
ALL_CAUSES = "A-R_V-Y"
_ALL_CAUSES_ALIASES = ("A-R_V-Y", "TOTAL")

# The 13 Level 1 causes of death (ICD-10 chapters) used in the decomposition.
# Edit this mapping if your Eurostat selection uses a different set of causes.
CAUSES = {
    "A_B": "Infectious & parasitic",
    "C00-D48": "Neoplasms",
    "E": "Endocrine & metabolic",
    "F": "Mental & behavioural",
    "G_H": "Nervous system",
    "I": "Circulatory system",
    "J": "Respiratory system",
    "K": "Digestive system",
    "M": "Musculoskeletal",
    "N": "Genitourinary",
    "Q": "Congenital malformations",
    "R": "Ill-defined causes",
    "V01-Y89": "External causes",
}


def _download() -> dict:
    """Query the Eurostat JSON-stat API for every country, both years, 14 rates."""
    params = [("format", "JSON"), ("lang", "EN"), ("unit", "RT"), ("sex", "T"),
              ("age", "TOTAL"), ("geoLevel", "country"),
              ("time", BASE_YEAR), ("time", REF_YEAR)]
    params += [("icd10", code) for code in (*_ALL_CAUSES_ALIASES, *CAUSES)]
    with urllib.request.urlopen(f"{API_URL}?{urlencode(params)}", timeout=60) as resp:
        return json.load(resp)


def _parse(jsonstat: dict) -> tuple[dict, dict]:
    """Turn the flat JSON-stat value array into rates[geo][cause][year] and geo names."""
    dims, sizes = jsonstat["id"], jsonstat["size"]
    index = {d: jsonstat["dimension"][d]["category"]["index"] for d in dims}
    names = jsonstat["dimension"]["geo"]["category"]["label"]

    # Strides of the row-major value array: position = sum(index_i * stride_i).
    strides = [1] * len(dims)
    for i in range(len(dims) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    def value(**coords):
        pos = sum(index[d][coords[d]] * s for d, s in zip(dims, strides) if d in coords)
        return jsonstat["value"].get(str(pos))

    rates = {}
    for geo in index["geo"]:
        rates[geo] = {}
        for year in (BASE_YEAR, REF_YEAR):
            totals = [value(icd10=c, geo=geo, time=year) for c in _ALL_CAUSES_ALIASES]
            rates[geo].setdefault(ALL_CAUSES, {})[year] = next((t for t in totals if t is not None), None)
            for cause in CAUSES:
                rates[geo].setdefault(cause, {})[year] = value(icd10=cause, geo=geo, time=year)
    return rates, names


def load_rates(refresh: bool = False) -> tuple[dict, dict]:
    """Return (rates, country_names). Uses the local cache unless refresh=True."""
    if refresh or not CACHE_FILE.exists():
        CACHE_FILE.parent.mkdir(exist_ok=True)
        CACHE_FILE.write_text(json.dumps(_download()), encoding="utf-8")
    return _parse(json.loads(CACHE_FILE.read_text(encoding="utf-8")))


def complete_countries(rates: dict, names: dict) -> dict:
    """Countries (other than Hungary) with all 14 rates for both years.

    Rates must be positive: a zero rate (tiny countries, rare causes) makes the
    ratio Investigated / Comparator undefined.
    """
    return {
        geo: names[geo]
        for geo, by_cause in rates.items()
        if geo != INVESTIGATED
        and all(v is not None and v > 0 for years in by_cause.values() for v in years.values())
    }
