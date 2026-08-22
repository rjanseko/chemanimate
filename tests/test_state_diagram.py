"""Cycle-aware chemical state model tests (no Manim required)."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from chemanimate.demos.mescaline import mescaline_citrate_state_diagram
from chemanimate.process import (
    ChemicalState,
    ChemicalStateDiagram,
    StateTransition,
    Term,
    compile_state_video,
    reagent,
)


def _small_diagram() -> ChemicalStateDiagram:
    a = reagent("a", "A", "O", tex="A")
    b = reagent("b", "B", "N", tex="B")
    states = (
        ChemicalState("a", "A", (Term(a),)),
        ChemicalState("b", "B", (Term(b),)),
    )
    transitions = (
        StateTransition("forward", "a", "b", "forward", (Term(a),), (Term(b),)),
        StateTransition("reverse", "b", "a", "reverse", (Term(b),), (Term(a),)),
        StateTransition(
            "loop", "a", "a", "loop", (Term(a),), (Term(a),), reversible=True
        ),
    )
    return ChemicalStateDiagram("small", states, transitions)


def test_unique_keys_and_known_endpoints_are_required():
    water = reagent("water", "water", "O", tex="H2O")
    state = ChemicalState("water", "water", (Term(water),))
    with pytest.raises(ValueError, match="Duplicate state"):
        ChemicalStateDiagram("bad", (state, state), ())
    transition = StateTransition(
        "missing", "water", "steam", "vaporize", (Term(water),), (Term(water),)
    )
    with pytest.raises(ValueError, match="unknown endpoint"):
        ChemicalStateDiagram("bad", (state,), (transition,))


def test_reciprocal_edges_equilibrium_pairs_and_neighbors():
    diagram = _small_diagram()
    assert diagram.equilibrium_pairs == (("a", "b"),)
    assert diagram.outgoing_neighbors("a") == ("b", "a")
    assert diagram.incoming_neighbors("a") == ("b", "a")
    assert len(diagram.transitions_between("a", "b")) == 1


def test_cycles_scc_reachability_and_shortest_path():
    diagram = _small_diagram()
    assert diagram.strongly_connected_components == (("a", "b"),)
    assert diagram.cycles == (("a", "b"),)
    assert diagram.reachable("a") == ("b",)
    assert diagram.shortest_path("a", "b") == ("a", "b")


def test_reversible_transition_is_semantically_bidirectional():
    a = reagent("a", "A", "O", tex="A")
    b = reagent("b", "B", "O", tex="B")
    states = (
        ChemicalState("a", "A", (Term(a),)),
        ChemicalState("b", "B", (Term(b),)),
    )
    transition = StateTransition(
        "eq", "a", "b", "equilibrium", (Term(a),), (Term(b),), equilibrium=True
    )
    diagram = ChemicalStateDiagram("equilibrium", states, (transition,))
    assert transition.reversible
    assert diagram.shortest_path("b", "a") == ("b", "a")
    assert diagram.shortest_path("b", "a", semantic=False) == ()


def test_transition_balance_warnings_use_rdkit_terms():
    hydroxide = reagent("oh", "hydroxide", "[OH-]", tex="OH-")
    water = reagent("water", "water", "O", tex="H2O")
    broken = StateTransition(
        "broken",
        "a",
        "b",
        "missing proton",
        (Term(hydroxide),),
        (Term(water),),
    )
    assert broken.atom_balance() == {"H": 1.0}
    assert any("charge imbalance" in warning for warning in broken.warnings())


def test_mescaline_state_example_has_equilibria_loop_cycle_and_balance():
    diagram = mescaline_citrate_state_diagram()
    assert len(diagram.states) == 6
    assert len(diagram.transitions) == 8
    assert diagram.validate() == []
    assert ("freebase_aq", "oil") in diagram.equilibrium_pairs
    assert any(t.source == t.target for t in diagram.transitions)
    assert diagram.cycles
    path = diagram.shortest_path("acidic", "oil")
    assert path[0] == "acidic" and path[-1] == "oil"


def test_process_model_imports_when_manim_is_unavailable():
    script = (
        "import sys; sys.modules['manim'] = None; "
        "import chemanimate.process as p; "
        "from chemanimate.demos.mescaline import mescaline_citrate_state_diagram; "
        "assert p.ChemicalStateDiagram and p.compile_state_video; "
        "d = mescaline_citrate_state_diagram(); "
        "assert p.compile_state_video(d, source='acidic', target='oil')"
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


def test_mescaline_state_video_plan_is_continuous_and_deterministic():
    diagram = mescaline_citrate_state_diagram()
    path = (
        "citrate_a2",
        "citrate_a3",
        "precipitate",
        "deprotonate",
        "oil_out",
    )
    first = compile_state_video(
        diagram,
        transition_ids=path,
        source="acidic",
        target="oil",
        branch_policy="announce",
    )
    second = compile_state_video(
        diagram,
        transition_ids=path,
        source="acidic",
        target="oil",
        branch_policy="announce",
    )
    assert first.diagram is diagram
    assert first.transition_ids == second.transition_ids == path
    assert first.state_ids == (
        "acidic",
        "buffer_a2",
        "buffer_a3",
        "buffer_removed",
        "freebase_aq",
        "oil",
    )
    assert tuple(segment.kind for segment in first.segments) == (
        "state",
        "transition",
        "state",
        "transition",
        "state",
        "transition",
        "state",
        "transition",
        "state",
        "transition",
        "state",
    )
    assert "lime_reservoir" in first.omitted_transition_ids


def test_state_video_rejects_discontinuous_or_invalid_paths():
    diagram = mescaline_citrate_state_diagram()
    with pytest.raises(ValueError, match="discontinuous"):
        compile_state_video(
            diagram,
            transition_ids=("citrate_a2", "deprotonate"),
            source="acidic",
        )
    with pytest.raises(KeyError, match="No transition"):
        compile_state_video(diagram, transition_ids=("missing",), source="acidic")
    with pytest.raises(ValueError, match="not requested target"):
        compile_state_video(
            diagram,
            transition_ids=("citrate_a2",),
            source="acidic",
            target="oil",
        )


def test_state_video_reversible_edges_and_branch_policy():
    diagram = mescaline_citrate_state_diagram()
    reverse = compile_state_video(
        diagram,
        transition_ids=("citrate_a2",),
        source="buffer_a2",
        target="acidic",
    )
    assert reverse.state_ids == ("buffer_a2", "acidic")
    assert reverse.reversed_transitions == (True,)
    shortest = compile_state_video(
        diagram,
        source="acidic",
        target="oil",
        branch_policy="exclude",
    )
    assert shortest.transition_ids == (
        "citrate_a2",
        "citrate_a3",
        "precipitate",
        "deprotonate",
        "oil_out",
    )
    with pytest.raises(ValueError, match="Unknown branch policy"):
        compile_state_video(
            diagram,
            source="acidic",
            target="oil",
            branch_policy="visit",  # type: ignore[arg-type]
        )


def test_cielo_new_scene_is_exported_and_listed():
    from chemanimate import cli, scenes

    assert scenes.CIELO_new
    assert "CIELO_new" in scenes.__all__
    assert "CIELO_new" in cli.DEMO_SCENES
