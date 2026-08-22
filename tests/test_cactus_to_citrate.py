"""Focused headless tests for the water-addition-to-crystal roadmap."""

from __future__ import annotations

import os
import subprocess
import sys

from chemanimate.demos.cactus import (
    CACTUS_TO_CRYSTALS_ACTS,
    CACTUS_TO_CRYSTALS_TRANSITION_PATH,
    cactus_to_citrate_state_diagram,
    cactus_to_citrate_video_plan,
)


EXPECTED_STATES = (
    "dry_mix",
    "hydrated_matrix",
    "basic_matrix",
    "freebase_matrix",
    "two_phases",
    "partitioned",
    "organic_fraction",
    "citrate_pairs",
    "supersaturated",
    "nuclei",
    "crystals",
)


def test_roadmap_begins_at_water_addition_and_covers_crystal_growth():
    plan = cactus_to_citrate_video_plan()
    assert plan.state_ids == EXPECTED_STATES
    assert plan.transition_ids == CACTUS_TO_CRYSTALS_TRANSITION_PATH
    assert plan.transition_ids[0] == "add_water"
    assert plan.transition_ids[-1] == "grow_crystals"
    assert {
        transition.kind for transition in plan.transitions
    } >= {
        "hydration",
        "equilibrium",
        "acid_base",
        "partition",
        "phase_transfer",
        "nucleation",
        "crystallization",
    }


def test_compiled_traversal_is_deterministic_continuous_and_complete():
    first = cactus_to_citrate_video_plan()
    second = cactus_to_citrate_video_plan()
    assert first.state_ids == second.state_ids
    assert first.transition_ids == second.transition_ids
    assert tuple(segment.index for segment in first.segments) == tuple(
        range(len(first.segments))
    )
    for left, transition, right in zip(
        first.states, first.transitions, first.states[1:]
    ):
        assert transition.source == left.key
        assert transition.target == right.key
    covered = tuple(
        transition_id
        for act in CACTUS_TO_CRYSTALS_ACTS
        for transition_id in act.transition_ids
    )
    assert covered == CACTUS_TO_CRYSTALS_TRANSITION_PATH


def test_model_contains_no_operating_parameters():
    diagram = cactus_to_citrate_state_diagram()
    for state in diagram.states:
        assert state.ph is None
        assert state.temperature_c is None
        assert state.energy is None
        assert state.free_energy is None
    for transition in diagram.transitions:
        assert transition.conditions is None
        assert transition.rate_constant is None
        assert transition.equilibrium_constant is None
        assert transition.note is None
    display_text = " ".join(
        [
            diagram.title,
            diagram.subtitle,
            *(state.title + " " + state.note for state in diagram.states),
            *(transition.title for transition in diagram.transitions),
        ]
    ).lower()
    forbidden = (
        "grams",
        "millilit",
        "degrees",
        "minutes",
        "hours",
        "yield",
        " ratio ",
        "extraction count",
        "target ph",
    )
    assert not any(term in f" {display_text} " for term in forbidden)


def test_phase_and_crystal_semantics_are_explicit():
    diagram = cactus_to_citrate_state_diagram()
    partition = diagram.transition("partition_freebase")
    salt = diagram.transition("form_citrate_ion_pair")
    growth = diagram.transition("grow_crystals")
    assert partition.kind == "partition" and partition.reversible
    assert salt.kind == "acid_base"
    assert growth.kind == "crystallization"
    assert "not calcium citrate" in diagram.state("crystals").note.lower()
    assert "(MesH)H2Cit * 1.5 H2O" in {
        term.reagent.tex for term in diagram.state("crystals").composition
    }


def test_roadmap_imports_with_manim_blocked():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "from chemanimate.demos.cactus import cactus_to_citrate_video_plan; "
        "p = cactus_to_citrate_video_plan(); "
        "assert p.state_ids[0] == 'dry_mix'; "
        "assert p.state_ids[-1] == 'crystals'"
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


def test_scene_is_exported_and_listed():
    from chemanimate import cli, scenes

    assert scenes.CactusToCitrateCrystals
    assert "CactusToCitrateCrystals" in scenes.__all__
    assert "CactusToCitrateCrystals" in cli.DEMO_SCENES

    scene = scenes.CactusToCitrateCrystals()
    molecule = scene._molecule("COc1cc(CCN)cc(OC)c1OC", "Mes")
    assert molecule.render_style.name == "skeletal"
