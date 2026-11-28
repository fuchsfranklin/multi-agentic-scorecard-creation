"""The calculator has to reproduce every published table before any model output means anything."""
import pytest

from scorecard import asco
from scorecard.asco import Efficacy, Bonus, Toxicity
from scorecard.gold import GOLD


def _published(trial_id):
    g = GOLD[trial_id]
    pts = None
    if g["tox_points_experimental"] is not None:
        pts = (g["tox_points_experimental"], g["tox_points_control"])
    bonus = Bonus(g["tail_of_curve"], g["tail_endpoint"], g["palliation"], g["qol"], None)
    return g, asco.score(g["setting"], Efficacy(g["measure"], g["hazard_ratio"]), bonus=bonus, tox_points=pts)


@pytest.mark.parametrize("trial_id", list(GOLD))
def test_reproduces_published_table(trial_id):
    g, sc = _published(trial_id)
    assert sc.clinical_benefit == g["clinical_benefit"]
    assert sc.toxicity == g["toxicity"]
    assert sc.total_bonus == g["total_bonus"]
    assert sc.net_health_benefit == g["net_health_benefit"]


@pytest.mark.parametrize("trial_id", ["ipilimumab_eortc18071", "ibrutinib_resonate2"])
def test_appendix_counts_give_published_points(trial_id):
    g = GOLD[trial_id]
    assert asco.points_from_counts(*g["tox_counts_experimental"]) == g["tox_points_experimental"]
    assert asco.points_from_counts(*g["tox_counts_control"]) == g["tox_points_control"]


def test_item_list_matches_counts():
    items = [Toxicity("a", "experimental", "1-2", 12), Toxicity("b", "experimental", "3-4", 3),
             Toxicity("c", "control", "1-2", 4), Toxicity("d", "control", "3-4", 7)]
    assert asco.toxicity_points(items, "experimental") == 1.0 + 1.5
    assert asco.toxicity_points(items, "control") == 0.5 + 2.0


def test_toxicity_capped_and_signed():
    assert asco.toxicity_score(100, 10) == -20.0
    assert asco.toxicity_score(10, 100) == 18.0  # 90% fewer points
    assert asco.toxicity_score(0, 100) == 20.0
    assert asco.toxicity_score(None, 10) == 0.0
    assert asco.toxicity_score(10, 10, unresolved_at_1_year=True) == -5.0


def test_progression_hr_weighted_in_advanced_only():
    adv = asco.score("advanced", Efficacy("hr_progression", 0.5))
    assert adv.clinical_benefit == 40.0
    adj = asco.score("adjuvant", Efficacy("hr_dfs", 0.5))
    assert adj.clinical_benefit == 50.0


def test_adjuvant_ignores_advanced_only_bonuses():
    sc = asco.score("adjuvant", Efficacy("hr_death", 0.8), bonus=Bonus(palliation=True, qol=True))
    assert sc.total_bonus == 0.0


def test_tail_bonus_depends_on_endpoint():
    os_ = asco.score("advanced", Efficacy("hr_death", 0.8), bonus=Bonus(True, "OS"))
    pfs = asco.score("advanced", Efficacy("hr_death", 0.8), bonus=Bonus(True, "PFS"))
    assert (os_.total_bonus, pfs.total_bonus) == (20.0, 16.0)


def test_medians_and_unknown_setting():
    sc = asco.score("advanced", Efficacy("median_os", experimental=15.0, control=10.0))
    assert sc.clinical_benefit == 50.0
    with pytest.raises(ValueError):
        asco.score("metastatic", Efficacy())


def test_round_half_up():
    assert asco.round_half_up(0.105, 2) == 0.11
    assert asco.round_half_up(2.25, 1) == 2.3
