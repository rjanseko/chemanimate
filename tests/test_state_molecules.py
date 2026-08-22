"""Headless molecular-selection tests for state-roadmap videos."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from chemanimate.demos.mescaline import (
    MESCALINE_CITRATE_TRANSITION_PATH,
    mescaline_citrate_state_diagram,
)
from chemanimate.process import compile_molecular_video
from chemanimate.process.state_video import compile_state_video


def _plan():
    return compile_state_video(
        mescaline_citrate_state_diagram(),
        transition_ids=MESCALINE_CITRATE_TRANSITION_PATH,
        source="acidic",
        target="oil",
        branch_policy="announce",
    )


def test_principal_species_selection_covers_every_traversed_state():
    spec = compile_molecular_video(_plan())
    assert tuple(item.state_id for item in spec.states) == spec.plan.state_ids
    actors = {
        item.state_id: tuple(actor.reagent_id for actor in item.actors)
        for item in spec.states
    }
    assert actors["acidic"] == ("mescalinium", "dihydrogen_citrate")
    assert actors["buffer_a3"] == ("mescalinium", "citrate", "calcium")
    assert actors["buffer_removed"] == ("mescalinium", "calcium_citrate")
    assert actors["freebase_aq"] == ("mescaline",)
    assert actors["oil"] == ("mescaline_oil",)
    assert all("water" not in selected for selected in actors.values())


def test_molecular_specs_reference_every_original_segment_continuously():
    spec = compile_molecular_video(_plan())
    indices = sorted(
        [item.segment_index for item in spec.states]
        + [item.segment_index for item in spec.transitions]
    )
    assert indices == list(range(len(spec.plan.segments)))
    for transition in spec.transitions:
        segment = spec.plan.segments[transition.segment_index]
        assert segment.key == transition.transition_id
        assert segment.source.key == transition.source_state_id
        assert segment.target.key == transition.target_state_id


def test_override_registry_controls_order_and_validates_keys():
    plan = _plan()
    spec = compile_molecular_video(
        plan,
        selection_overrides={"buffer_a3": ("calcium", "citrate")},
    )
    assert tuple(actor.reagent_id for actor in spec.state("buffer_a3").actors) == (
        "calcium",
        "citrate",
    )
    with pytest.raises(KeyError, match="Unknown selection override"):
        compile_molecular_video(
            plan, selection_overrides={"buffer_a3": ("water",)}
        )
    with pytest.raises(KeyError, match="untraversed states"):
        compile_molecular_video(plan, selection_overrides={"missing": ("calcium",)})


def test_mescaline_transition_continuity_metadata_is_explicit():
    spec = compile_molecular_video(_plan())
    a2 = spec.transition("citrate_a2").continuity
    assert any(
        pair.source_reagent_id == "dihydrogen_citrate"
        and pair.target_reagent_id == "hydrogen_citrate"
        and pair.focus == "carboxyl"
        for pair in a2
    )
    deprotonate = spec.transition("deprotonate").continuity
    assert any(
        pair.source_reagent_id == "mescalinium"
        and pair.target_reagent_id == "mescaline"
        and pair.focus == "amine"
        for pair in deprotonate
    )
    oil = spec.transition("oil_out").continuity
    assert any(pair.method == "phase_move" for pair in oil)
    precipitate = spec.transition("precipitate").continuity
    assert any(pair.method == "association" for pair in precipitate)


def test_molecular_planner_imports_with_manim_deliberately_unavailable():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "from chemanimate.process import compile_molecular_video, "
        "compile_state_video; "
        "from chemanimate.demos.mescaline import mescaline_citrate_state_diagram; "
        "d = mescaline_citrate_state_diagram(); "
        "p = compile_state_video(d, source='acidic', target='oil'); "
        "assert len(compile_molecular_video(p).states) == 6"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, ["src", env.get("PYTHONPATH", "")])
    )
    done = subprocess.run(
        [sys.executable, "-c", script],
        cwd=os.path.dirname(os.path.dirname(__file__)),
        env=env,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
