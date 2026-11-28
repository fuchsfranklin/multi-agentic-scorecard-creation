"""Published scorecards from Schnipper et al., J Clin Oncol 2016;34:2925-34 (Tables 1-4, A3, A4).

Only evaluate.py may import this module. tests/test_leakage.py fails if anything else does,
because the old version of this project leaked these numbers into its prompts.

Toxicity "points" are the framework's weighted counts, not adverse-event rates. For the two
trials with appendix tables the points can be rebuilt from the bucket counts, which the tests do.
"""

GOLD = {
    "enzalutamide_affirm": {
        "table": "Table 1",
        "setting": "advanced",
        "measure": "hr_death",
        "hazard_ratio": 0.63,
        "clinical_benefit": 37.0,
        "tox_points_experimental": 15.0,
        "tox_points_control": 13.5,
        "toxicity": -2.2,
        "tail_of_curve": True,
        "tail_endpoint": "PFS",
        "palliation": True,
        "qol": True,
        "tfi": False,
        "total_bonus": 36.0,
        "net_health_benefit": 70.8,
        "cost": "$8,495 per month",
    },
    "trastuzumab_b31_n9831": {
        "table": "Table 2",
        "setting": "adjuvant",
        "measure": "hr_death",
        "hazard_ratio": 0.59,
        "clinical_benefit": 41.0,
        # Table 2 leaves toxicity blank, so the paper scores it as 0.
        "tox_points_experimental": None,
        "tox_points_control": None,
        "toxicity": 0.0,
        "tail_of_curve": False,
        "tail_endpoint": "none",
        "palliation": False,
        "qol": False,
        "tfi": False,
        "total_bonus": 0.0,
        "net_health_benefit": 41.0,
        "cost": "$73,166 total course",
    },
    "ipilimumab_eortc18071": {
        "table": "Table 3 and A3",
        "setting": "adjuvant",
        "measure": "hr_dfs",  # the trial calls it recurrence-free survival
        "hazard_ratio": 0.75,
        "clinical_benefit": 25.0,
        "tox_points_experimental": 38.5,
        "tox_points_control": 28.0,
        "tox_counts_experimental": (1, 14, 12, 3),
        "tox_counts_control": (7, 8, 11, 0),
        "toxicity": -7.6,
        "tail_of_curve": False,
        "tail_endpoint": "none",
        "palliation": False,
        "qol": False,
        "tfi": False,
        "total_bonus": 0.0,
        "net_health_benefit": 17.4,
        "cost": "$458,858 total course",
    },
    "ibrutinib_resonate2": {
        "table": "Table 4 and A4",
        "setting": "advanced",
        "measure": "hr_death",
        "hazard_ratio": 0.16,
        "clinical_benefit": 84.0,
        "tox_points_experimental": 27.5,
        "tox_points_control": 20.5,
        # bucket order: grade 1-2 <10%, grade 1-2 >=10%, grade 3-4 <5%, grade 3-4 >=5%
        "tox_counts_experimental": (0, 8, 13, 0),
        "tox_counts_control": (3, 5, 8, 1),
        "toxicity": -6.8,
        "tail_of_curve": False,
        "tail_endpoint": "none",
        "palliation": False,
        "qol": False,
        "tfi": False,
        "total_bonus": 0.0,
        "net_health_benefit": 77.2,
        "cost": "$35,770 per 4 months",
    },
}
