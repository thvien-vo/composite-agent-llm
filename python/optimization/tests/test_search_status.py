"""Status of an exact search that stops early (api.OptimizationResult.status): a stop is not a proof.

    proven_optimal / feasible_not_proven / infeasible / timeout_no_design

Reference: 10/12/2026, requests D02 and D10 of tests/agent_eval were reported "infeasible" by optimize(method=
"exhaustive") although the search had only stopped. The time limit is forced in three ways: a real limit of 0 s; a fake
clock that jumps past the limit after a given number of readings (so that the search stops at a chosen place); and the
arrangement cap of exact_full set to 0 (the stop of D02 and D10)."""
import json

import pytest

from optimization import exhaustive as ex
from optimization.api import make_problem, optimize, result_status
from optimization.rules import Rules

EASY = (-1e4, 0, 5e3)            # 22-24 plies of IM7/8552 are enough
HARD = (-2.5e6, -2.5e6, 0)       # no design of 64 plies


class Clock:
    """time.perf_counter() that stays at 0 for n readings and is 10^6 s later after that."""

    def __init__(self, n):
        self.left = n

    def perf_counter(self):
        self.left -= 1
        return 0.0 if self.left >= 0 else 1e6


def stop_after(monkeypatch, n):
    monkeypatch.setattr(ex, "time", Clock(n))


def consistent(r):
    """What every result must satisfy, whatever its status."""
    assert r.feasible == (r.status in ("proven_optimal", "feasible_not_proven"))
    if r.stacking_deg:
        assert len(r.stacking_deg) == r.n_plies and all(r.rules_check.values())
        assert r.feasible == (r.margin >= r.safety_factor)
    else:
        assert r.n_plies == 0 and r.margin is None and r.status in ("infeasible", "timeout_no_design")
    assert r.status in r.summary()
    json.dumps(r.to_dict(), allow_nan=False, default=float)
    return r


@pytest.mark.parametrize("search, feasible, status", [
    ("optimal", True, "proven_optimal"), ("infeasible", False, "infeasible"),
    ("optimal", False, "timeout_no_design"),                  # the reported 16 x 16 margin is below the safety factor
    ("not proven (time limit)", True, "feasible_not_proven"), ("not proven (time limit)", False, "timeout_no_design"),
    ("unknown (time limit)", True, "feasible_not_proven"), ("unknown (time limit)", False, "timeout_no_design"),
    ("incomplete", True, "feasible_not_proven"), ("incomplete", False, "timeout_no_design"),
    ("feasible", True, "feasible"), ("feasible", False, "no feasible design found"),
    ("infeasible (heuristic)", False, "no feasible design found")])
def test_status_words(search, feasible, status):
    assert result_status(search, feasible) == status


# ----------------------------------------------------------------------------------- fewest plies
def test_min_plies_zero_time(im7):
    """Nothing could be searched: no design, and no claim that there is none (it used to raise RuntimeError)."""
    r = consistent(optimize(EASY, material=im7, method="exhaustive", time_limit=0.0))
    assert r.status == "timeout_no_design" and r.stacking_deg == [] and "time limit" in r.search_status
    assert r.n_lower_bound == 8 and any("not a proof" in w for w in r.warnings)


def test_min_plies_stop_before_a_feasible_design(im7, monkeypatch):
    """Stopped after some ply counts were proven infeasible: the best design found is below the safety factor."""
    whole = consistent(optimize(EASY, material=im7, method="exhaustive", time_limit=600))
    assert whole.status == "proven_optimal" and whole.gap is None
    stop_after(monkeypatch, 12)
    r = consistent(optimize(EASY, material=im7, method="exhaustive", time_limit=600))
    assert r.status == "timeout_no_design" and r.stacking_deg and r.margin < 1.5
    assert 8 < r.n_lower_bound <= whole.n_plies               # a valid bound of the true optimum
    assert any("NOT PROVEN INFEASIBLE" in w for w in r.warnings)


def test_min_plies_stop_with_a_feasible_design(im7, monkeypatch):
    """Ply count fixed above the optimum and the clock stopped after the trial designs: a design that meets the
    safety factor, not proven to be the best."""
    stop_after(monkeypatch, 4)
    r = consistent(optimize(EASY, material=im7, method="exhaustive", rules=Rules(n_min=32, n_max=32), time_limit=600))
    assert r.status == "feasible_not_proven" and r.n_plies == 32 and r.margin >= 1.5
    assert r.gap == r.n_plies - r.n_lower_bound == 0 and r.gap_unit == "plies"


def test_min_plies_arrangement_cap(im7, monkeypatch):
    """The stop of requests D02 and D10: a ply-count combination with too many arrangements, long before the time
    limit. The status says neither "optimal" nor "infeasible", whatever the search had found."""
    whole = optimize(EASY, material=im7, method="exhaustive", time_limit=600)
    monkeypatch.setattr(ex, "FULL_ARRANGEMENT_CAP", 0)
    r = consistent(optimize(EASY, material=im7, method="exhaustive", time_limit=600))
    assert r.status in ("feasible_not_proven", "timeout_no_design") and "arrangement cap" in r.search_status
    assert r.n_lower_bound <= whole.n_plies
    if r.status == "feasible_not_proven":
        assert r.gap == r.n_plies - r.n_lower_bound >= 0


def test_min_plies_infeasible_is_proven(im7):
    """No 8-12 ply design can carry the load, and every ply count was searched: infeasible, with a design to show."""
    r = consistent(optimize(HARD, material=im7, method="exhaustive", rules=Rules(n_min=8, n_max=12), time_limit=600))
    assert r.status == "infeasible" and r.stacking_deg and r.margin < 1.5 and r.n_lower_bound is None
    assert any("INFEASIBLE (proven)" in w for w in r.warnings)


def test_min_plies_infeasible_needs_the_whole_range(im7):
    """The same load and range with no time left: not "infeasible" any more."""
    r = consistent(optimize(HARD, material=im7, method="exhaustive", rules=Rules(n_min=8, n_max=12), time_limit=0.0))
    assert r.status == "timeout_no_design"


def test_enumeration_stops(im7, monkeypatch):
    """The plain enumeration (closed-form buckling): the ply count it was busy with is not lost."""
    monkeypatch.setattr(ex, "CHUNK", 1 << 16)           # a part of the 3^12 strings of 24 plies
    kw = dict(material=im7, method="exhaustive", buckling_model="closed_form", time_limit=0.0)
    r = consistent(optimize((-1e4, 0, 0), rules=Rules(n_min=24, n_max=24), **kw))
    assert r.status == "feasible_not_proven" and r.n_plies == 24 and r.n_lower_bound == 24 and r.gap == 0
    r = consistent(optimize((-1e4, 0, 0), **kw))              # from 8 plies: stops long before 20
    assert r.status == "timeout_no_design" and r.n_lower_bound > 8


# ----------------------------------------------------------------------------------- fixed ply count
def test_max_margin_statuses(im7, monkeypatch):
    p = make_problem(EASY, material=im7)
    kw = dict(problem=p, objective="max_margin", method="exhaustive")
    assert consistent(optimize(None, fixed_plies=24, **kw)).status == "proven_optimal"
    assert consistent(optimize(None, fixed_plies=12, **kw)).status == "infeasible"
    r = consistent(optimize(None, fixed_plies=24, time_limit=0.0, **kw))
    assert r.status == "timeout_no_design" and r.stacking_deg == [] and r.stiffness is None
    stop_after(monkeypatch, 4)
    r = consistent(optimize(None, fixed_plies=32, **kw))
    assert r.status == "feasible_not_proven" and r.gap_unit == "relative" and r.gap >= 0
    assert not r.stiffness["proven"]


def test_max_stiffness_zero_time(im7):
    """With no time left the stiffest-laminate search evaluates its trial designs only."""
    p = make_problem(EASY, material=im7)
    kw = dict(problem=p, objective="max_stiffness", method="exhaustive")
    r = consistent(optimize(None, fixed_plies=32, time_limit=0.0, **kw))
    assert r.status == "feasible_not_proven" and r.gap_unit == "relative" and r.gap > 0
    assert r.search_status == "not proven (time limit)" and not r.stiffness["proven"]
    assert consistent(optimize(None, fixed_plies=16, **kw)).status == "infeasible"      # searched to the end: proven
    r = consistent(optimize(None, fixed_plies=16, time_limit=0.0, **kw))
    assert r.status == "timeout_no_design" and r.stacking_deg and r.margin < 1.5


def test_heuristics_prove_nothing(im7):
    ok = optimize((-1e4, 0, 0), material=im7, method="ga", seed=0, budget=300, rules=Rules(n_max=24))
    no = optimize(HARD, material=im7, method="ga", seed=0, budget=300, rules=Rules(n_max=12))
    assert ok.status == "feasible" and no.status == "no feasible design found"
