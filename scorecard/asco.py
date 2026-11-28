"""ASCO Value Framework (2016 revision) net health benefit.

Follows Figures 1 and 2 of Schnipper et al., J Clin Oncol 2016;34:2925-34. The models never
produce point values. They report trial facts, and everything below turns those into points.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from decimal import Decimal, ROUND_HALF_UP

ADVANCED = "advanced"
ADJUVANT = "adjuvant"

# Weight applied to the clinical benefit score, by efficacy measure and setting (step 1).
BENEFIT_WEIGHTS = {
    ADVANCED: {"hr_death": 1.0, "median_os": 1.0, "hr_progression": 0.8,
               "median_pfs": 0.8, "response_rate": 0.7},
    ADJUVANT: {"hr_death": 1.0, "median_os": 1.0, "hr_dfs": 1.0, "median_dfs": 1.0},
}
MEASURE_ORDER = {s: list(w) for s, w in BENEFIT_WEIGHTS.items()}

# grade band: (frequency cut-off in %, points below it, points at or above it)
TOX_WEIGHTS = {"1-2": (10.0, 0.5, 1.0), "3-4": (5.0, 1.5, 2.0)}
TOX_CAP = 20.0
BONUS_CAP = 60.0


def round_half_up(x: float, places: int = 1) -> float:
    # Python's round() is banker's rounding; the paper's tables round half up.
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


@dataclass
class Efficacy:
    measure: str = "none"
    hazard_ratio: float | None = None
    experimental: float | None = None  # median in months, or CR+PR rate in %
    control: float | None = None


@dataclass
class Toxicity:
    name: str
    arm: str  # "experimental" or "control"
    grade_band: str  # "1-2" or "3-4"
    frequency_pct: float


@dataclass
class Bonus:
    tail_of_curve: bool = False
    tail_endpoint: str = "none"  # OS, PFS or DFS
    palliation: bool = False
    qol: bool = False
    tfi_improvement_pct: float | None = None


@dataclass
class Scorecard:
    setting: str
    clinical_benefit: float
    toxicity: float
    bonus: dict = field(default_factory=dict)
    total_bonus: float = 0.0
    net_health_benefit: float = 0.0
    tox_points_experimental: float | None = None
    tox_points_control: float | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def clinical_benefit(eff: Efficacy, setting: str) -> float:
    weight = BENEFIT_WEIGHTS[setting].get(eff.measure)
    if weight is None:
        return 0.0
    if eff.measure.startswith("hr_"):
        if eff.hazard_ratio is None:
            return 0.0
        raw = (1.0 - eff.hazard_ratio) * 100.0
    elif eff.measure == "response_rate":
        # Figure 1, step 1.E reads as the test regimen's CR+PR rate times 100, times 0.7.
        if eff.experimental is None:
            return 0.0
        raw = eff.experimental
    else:
        if not eff.experimental or not eff.control:
            return 0.0
        raw = (eff.experimental - eff.control) / eff.control * 100.0
    return raw * weight


def toxicity_points(items: list[Toxicity], arm: str) -> float | None:
    """Sum of weights for one arm, or None when nothing was reported for that arm."""
    mine = [t for t in items if t.arm == arm and t.grade_band in TOX_WEIGHTS]
    if not mine:
        return None
    total = 0.0
    for t in mine:
        cut, low, high = TOX_WEIGHTS[t.grade_band]
        total += low if t.frequency_pct < cut else high
    return total


def points_from_counts(g12_lt10: int, g12_ge10: int, g34_lt5: int, g34_ge5: int) -> float:
    # The paper's appendix tables report counts of toxicities in each frequency bucket.
    return 0.5 * g12_lt10 + 1.0 * g12_ge10 + 1.5 * g34_lt5 + 2.0 * g34_ge5


def toxicity_score(exp_points: float | None, ctrl_points: float | None,
                   unresolved_at_1_year: bool = False) -> float:
    if exp_points is None or ctrl_points is None:
        score = 0.0  # not assessable, which is how Table 2 treats the trastuzumab trial
    elif ctrl_points == 0:
        score = -TOX_CAP if exp_points > 0 else 0.0
    else:
        # Tables 1, 3 and 4 round the relative difference to two places before scaling by 20.
        rel = round_half_up(exp_points / ctrl_points - 1.0, 2)
        score = max(-TOX_CAP, min(TOX_CAP, -rel * 20.0))
    if unresolved_at_1_year:
        score -= 5.0
    return score


def bonus_points(b: Bonus, setting: str) -> dict:
    if setting == ADJUVANT:
        return {"tail_of_curve": 20.0 if b.tail_of_curve else 0.0}
    tail = 0.0
    if b.tail_of_curve:
        tail = 20.0 if b.tail_endpoint == "OS" else 16.0
    tfi = 0.0
    if b.tfi_improvement_pct and b.tfi_improvement_pct > 0:
        tfi = b.tfi_improvement_pct / 100.0 * 20.0
    return {"tail_of_curve": tail, "palliation": 10.0 if b.palliation else 0.0,
            "qol": 10.0 if b.qol else 0.0, "treatment_free_interval": tfi}


def score(setting: str, efficacy: Efficacy, toxicities: list[Toxicity] | None = None,
          bonus: Bonus | None = None, unresolved_at_1_year: bool = False,
          tox_points: tuple[float, float] | None = None) -> Scorecard:
    """Full scorecard. tox_points overrides the per-item toxicity list when only totals are known."""
    if setting not in BENEFIT_WEIGHTS:
        raise ValueError(f"unknown setting {setting!r}")
    cb = clinical_benefit(efficacy, setting)
    if tox_points is not None:
        exp_pts, ctrl_pts = tox_points
    else:
        items = toxicities or []
        exp_pts, ctrl_pts = toxicity_points(items, "experimental"), toxicity_points(items, "control")
    tox = toxicity_score(exp_pts, ctrl_pts, unresolved_at_1_year)
    parts = bonus_points(bonus or Bonus(), setting)
    total = min(sum(parts.values()), BONUS_CAP)
    return Scorecard(
        setting=setting,
        clinical_benefit=round_half_up(cb),
        toxicity=round_half_up(tox),
        bonus={k: round_half_up(v) for k, v in parts.items()},
        total_bonus=round_half_up(total),
        net_health_benefit=round_half_up(cb + tox + total),
        tox_points_experimental=exp_pts,
        tox_points_control=ctrl_pts,
    )
