"""Health convergence of Hungary: Kitagawa decomposition GUI (Flet).

Run:  python main.py

Pick a comparator country. The app shows:
  * the all-cause mortality-rate ratio Hungary/comparator in 2011 and 2019,
  * the decomposition of its change into cause effects (sum Kp) and the composition effect (sum Kpp),
  * a waterfall chart and a per-cause table (V0, V1, k, Kp, Kpp).

=====================================================================================
INTERPRETATION - Hungary vs Czechia (CZ), 2011 -> 2019
(Eurostat hlth_cd_asdr2, age-standardised death rates per 100 000, both sexes)
=====================================================================================
All-cause ratio (sum of the 13 causes): V0 = 0.969 in 2011, V1 = 1.190 in 2019,
k = +0.221. (Eurostat's own all-cause rates give 0.970 -> 1.189, so the 13
causes cover total mortality almost completely.)

So in 2011, Hungary's age-standardised mortality was about 3% *below* Czechia's,
but in 2019 it was 19% *above* it. Measured by the ratio, Hungary did not converge
towards Czechia: it diverged.

Decomposition of k = +0.221:
  * sum(Kp)  = +0.236  ->  the "true" change, 0.969 -> 1.205
  * sum(Kpp) = -0.015  ->  composition effect
The composition effect is negative, i.e. favourable for Hungary. Czechia's cause
structure shifted away from circulatory diseases (Kpp = -0.099; its share of
Czech mortality fell sharply). It shifted towards causes where Hungary's ratio
is low: endocrine/metabolic (V 0.68-0.95), nervous system (0.57-0.68),
genitourinary (0.51-0.60) and infectious (0.36-0.39). Weight also moved to
causes where Hungary does badly, such as mental disorders (V 2.0-2.5) and
respiratory diseases (Kpp about +0.018 each), but this only partly offsets the
shift. So the real deterioration is slightly worse than the headline: about
0.969 -> 1.205 rather than 0.969 -> 1.190.

Which causes drive it (Kp, largest first):
  * Circulatory system  Kp = +0.231 (V 0.88 -> 1.35). Almost the whole divergence.
    Czechia's circulatory mortality fell sharply (716 -> 530); Hungary's rose (633 -> 715).
  * Neoplasms           Kp = +0.015 (V 1.13 -> 1.20). Cancer mortality fell faster in Czechia.
  * Respiratory system  Kp = +0.007 and Mental & behavioural Kp = +0.006 also add to divergence.
  * Convergence came from endocrine/metabolic (-0.010, mostly because Czech diabetes-related
    mortality rose), digestive (-0.006, falling Hungarian liver-disease mortality), nervous
    system (-0.003) and external causes (-0.002). These are small compared with circulatory diseases.

Caveat (checking the data): Eurostat flags Hungary's 2011-2013 values with "d"
(definition differs). Hungary's all-cause rate jumps from 1292 (2012) to 1430
(2013) while Czechia's stays flat, and the circulatory rise drives most of the
result. A large part of the measured divergence is probably a break in
Hungary's series (coding or methodology) rather than a real health deterioration. The
2011 base year should be read with this in mind, and comparing against a later
unflagged base year (e.g. 2013) would be a sensible robustness check.
=====================================================================================
"""

import flet as ft

from kitagawa.chart import CONVERGE, DIVERGE, TOTAL, waterfall_png
from kitagawa.data import BASE_YEAR, REF_YEAR, complete_countries, load_rates
from kitagawa.decomposition import Decomposition, decompose

DEFAULT_COMPARATOR = "CZ"

# Design tokens: one neutral surface, white cards, two ink levels.
BG, CARD, BORDER = "#f6f6f4", "#ffffff", "#e7e6e2"
INK, MUTED = "#1f1f1d", "#76756f"
MAX_WIDTH = 1100


def card(*controls: ft.Control, padding: int = 20, col=None) -> ft.Container:
    """White rounded panel with a hairline border."""
    return ft.Container(ft.Column(list(controls), spacing=12), padding=padding, bgcolor=CARD,
                        border=ft.Border.all(1, BORDER), border_radius=14, col=col)


def caption(text: str) -> ft.Text:
    return ft.Text(text, size=12, color=MUTED)


def stat(label: str, value: float, signed: bool = False) -> ft.Container:
    """KPI tile: small label above a large number."""
    text = f"{value:+.3f}" if signed else f"{value:.3f}"
    return card(caption(label), ft.Text(text, size=26, weight=ft.FontWeight.W_600, color=INK),
                padding=16, col={"xs": 6, "md": 2.4})


def legend_item(color: str, label: str) -> ft.Row:
    return ft.Row([ft.Container(width=10, height=10, bgcolor=color, border_radius=2), caption(label)],
                  spacing=6, tight=True)


def verdict(result: Decomposition) -> ft.Container:
    """Pill stating in words whether Hungary converges."""
    converging = result.change < 0
    color = CONVERGE if converging else DIVERGE
    word = "Converging" if converging else "Diverging"
    return ft.Container(
        ft.Text(f"{word}  ·  ratio {result.v0:.2f} → {result.v1:.2f}", size=12,
                weight=ft.FontWeight.W_500, color=color),
        padding=ft.Padding.symmetric(horizontal=12, vertical=6), border_radius=20,
        bgcolor=ft.Colors.with_opacity(0.08, color))


def cause_table(result: Decomposition) -> ft.DataTable:
    """Per-cause results, sorted from strongest convergence to strongest divergence."""
    def num(v: float, signed: bool = True, bold: bool = False) -> ft.DataCell:
        return ft.DataCell(ft.Text(f"{v:+.4f}" if signed else f"{v:.3f}", color=INK,
                                   weight=ft.FontWeight.W_600 if bold else None,
                                   font_family="Consolas"))

    rows = [ft.DataRow([ft.DataCell(ft.Text(c.label, color=INK)),
                        num(c.v0, False), num(c.v1, False), num(c.k), num(c.kp), num(c.kpp)])
            for c in sorted(result.causes, key=lambda c: c.kp)]
    rows.append(ft.DataRow([ft.DataCell(ft.Text("Total", weight=ft.FontWeight.W_600, color=INK)),
                            num(result.v0, False, True), num(result.v1, False, True),
                            num(result.change, bold=True), num(result.cause_effect, bold=True),
                            num(result.composition_effect, bold=True)]))
    headers = ["Cause of death", f"V {BASE_YEAR}", f"V {REF_YEAR}", "k", "Kp", "Kpp"]
    return ft.DataTable(
        columns=[ft.DataColumn(ft.Text(h, size=12, color=MUTED), numeric=i > 0) for i, h in enumerate(headers)],
        rows=rows, column_spacing=32, heading_row_height=36, data_row_min_height=34, data_row_max_height=34,
        divider_thickness=0.5, horizontal_lines=ft.BorderSide(0.5, BORDER))


def main(page: ft.Page):
    page.title = "Hungary health convergence"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=CONVERGE)
    page.bgcolor = BG
    page.padding = 0
    page.scroll = ft.ScrollMode.AUTO
    page.window.width, page.window.height = 1200, 900

    content = ft.Column(spacing=16)
    picker = ft.Dropdown(label="Compare with", width=260, enable_filter=True, editable=True,
                         dense=True, filled=True, fill_color=CARD)
    state = {"rates": {}, "names": {}}

    def render(result: Decomposition, country: str) -> list[ft.Control]:
        """All result widgets for one comparator."""
        return [
            ft.Row([verdict(result),
                    caption(f"Eurostat all-cause ratio: {result.v0_reported:.3f} → {result.v1_reported:.3f}")],
                   spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.ResponsiveRow([
                stat(f"Ratio {BASE_YEAR}", result.v0),
                stat(f"Ratio {REF_YEAR}", result.v1),
                stat("Total change  k", result.change, signed=True),
                stat("Cause effects  ΣKp", result.cause_effect, signed=True),
                stat("Composition  ΣKpp", result.composition_effect, signed=True),
            ], spacing=12, run_spacing=12),
            card(
                ft.Row([ft.Text(f"Decomposition, Hungary vs {country}", size=16,
                                weight=ft.FontWeight.W_600, color=INK),
                        ft.Row([legend_item(CONVERGE, "Convergence"), legend_item(DIVERGE, "Divergence"),
                                legend_item(TOTAL, "Ratio")], spacing=16)],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Image(src=waterfall_png(result), fit=ft.BoxFit.CONTAIN),
            ),
            card(ft.Text("By cause of death", size=16, weight=ft.FontWeight.W_600, color=INK),
                 ft.Row([cause_table(result)], scroll=ft.ScrollMode.AUTO)),
        ]

    def show(_=None):
        if picker.value:
            geo = picker.value
            content.controls = render(decompose(state["rates"]["HU"], state["rates"][geo]), state["names"][geo])
            page.update()

    def load(refresh: bool = False):
        try:
            state["rates"], state["names"] = load_rates(refresh)
        except Exception as exc:  # network or parsing problem -> show it, keep the app alive
            content.controls = [ft.Text(f"Could not load Eurostat data: {exc}", color=DIVERGE)]
            page.update()
            return
        countries = complete_countries(state["rates"], state["names"])
        picker.options = [ft.DropdownOption(key=g, text=n)
                          for g, n in sorted(countries.items(), key=lambda kv: kv[1])]
        if picker.value not in countries:
            picker.value = DEFAULT_COMPARATOR if DEFAULT_COMPARATOR in countries else next(iter(countries))
        show()

    picker.on_select = show
    header = ft.Row([
        ft.Column([
            caption(f"EUROSTAT · AGE-STANDARDISED MORTALITY · {BASE_YEAR} → {REF_YEAR}"),
            ft.Text("Is Hungary converging?", size=30, weight=ft.FontWeight.W_700, color=INK),
            caption("Ratio of death rates, Hungary / comparator. Negative change = Hungary is catching up."),
        ], spacing=4),
        ft.Row([picker, ft.IconButton(ft.Icons.REFRESH, tooltip="Re-download Eurostat data",
                                      icon_color=MUTED, on_click=lambda _: load(True))], spacing=4),
    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.END, wrap=True)

    page.add(ft.Container(
        ft.Container(ft.Column([header, ft.Container(height=8), content], spacing=16),
                     width=MAX_WIDTH, padding=ft.Padding.symmetric(horizontal=8, vertical=32)),
        alignment=ft.Alignment.TOP_CENTER,
    ))
    load()


if __name__ == "__main__":
    ft.run(main)
