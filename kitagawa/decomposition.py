"""Health convergence measure and its Kitagawa decomposition.

Subscript 0 = base year (2011), 1 = reference year (2019).
    V = Investigated / Comparator            (mortality-rate ratio)
    k = V1 - V0                              (convergence; negative = Hungary catching up)
    w = Comparator / sum(Comparator)          (cause weight in the comparator's mortality)
    Kp  = mean(w0 * k, w1 * k)               (cause-specific contribution)
    Kpp = mean((w1 - w0) * V0, (w1 - w0) * V1)  (composition effect of that cause)

Because the all-cause ratio equals sum(w * V), the identity
    V1_total - V0_total = sum(Kp) + sum(Kpp)
holds exactly when the totals are taken as the sum of the 13 causes.
"""

from dataclasses import dataclass

from .data import ALL_CAUSES, BASE_YEAR, CAUSES, REF_YEAR


@dataclass
class CauseResult:
    code: str
    label: str
    v0: float
    v1: float
    k: float
    kp: float
    kpp: float


@dataclass
class Decomposition:
    causes: list[CauseResult]
    v0: float              # all-cause ratio, base year (sum of the 13 causes)
    v1: float              # all-cause ratio, reference year (sum of the 13 causes)
    v0_reported: float     # same ratio from Eurostat's own all-cause rate
    v1_reported: float

    @property
    def change(self) -> float:
        return self.v1 - self.v0

    @property
    def cause_effect(self) -> float:
        """sum(Kp): the 'true' change, net of shifts in the cause structure."""
        return sum(c.kp for c in self.causes)

    @property
    def composition_effect(self) -> float:
        """sum(Kpp): change caused only by the changing mix of causes."""
        return sum(c.kpp for c in self.causes)


def decompose(investigated: dict, comparator: dict) -> Decomposition:
    """Kitagawa decomposition of rates[cause][year] dicts (Hungary vs comparator)."""
    y0, y1 = BASE_YEAR, REF_YEAR
    comp_sum0 = sum(comparator[c][y0] for c in CAUSES)
    comp_sum1 = sum(comparator[c][y1] for c in CAUSES)
    inv_sum0 = sum(investigated[c][y0] for c in CAUSES)
    inv_sum1 = sum(investigated[c][y1] for c in CAUSES)

    results = []
    for code, label in CAUSES.items():
        v0 = investigated[code][y0] / comparator[code][y0]
        v1 = investigated[code][y1] / comparator[code][y1]
        k = v1 - v0
        w0 = comparator[code][y0] / comp_sum0
        w1 = comparator[code][y1] / comp_sum1
        kp = (w0 * k + w1 * k) / 2
        kpp = ((w1 * v0 - w0 * v0) + (w1 * v1 - w0 * v1)) / 2
        results.append(CauseResult(code, label, v0, v1, k, kp, kpp))

    return Decomposition(
        causes=results,
        v0=inv_sum0 / comp_sum0,
        v1=inv_sum1 / comp_sum1,
        v0_reported=investigated[ALL_CAUSES][y0] / comparator[ALL_CAUSES][y0],
        v1_reported=investigated[ALL_CAUSES][y1] / comparator[ALL_CAUSES][y1],
    )
