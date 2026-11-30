import pytest
from factories import make_move, make_pokemon

from agent.engine import search
from agent.engine.search import KO_TEMPO_BONUS, SearchCounter, get_best_action, get_state_value, max_node
from agent.engine.state import Action, GameState, Type


def test_picks_ko_move_when_available():
    weak_move = make_move(id="weak", base_power=1)
    strong_move = make_move(id="strong", base_power=100)
    state = GameState(
        friendly_pokemon=make_pokemon(spe=300, moves=(weak_move, strong_move)),
        opponent_pokemon=make_pokemon(spe=100, hp_percent=0.1, moves=(make_move(),)),
        friendly_bench=(),
    )

    result = get_best_action(state, 1)
    values = dict(result.action_values)

    assert result.action == Action(is_switch=False, index=1)
    assert values[Action(is_switch=False, index=1)] > values[Action(is_switch=False, index=0)]


def test_returns_value_for_every_legal_action():
    state = GameState(
        friendly_pokemon=make_pokemon(moves=(make_move(), make_move(move_type=Type.FIRE))),
        opponent_pokemon=make_pokemon(moves=(make_move(),)),
        friendly_bench=(make_pokemon(), make_pokemon(hp_percent=0)),
    )

    result = get_best_action(state, 1)
    switches = [action for action, _value in result.action_values if action.is_switch]

    assert len(result.action_values) == 3
    assert switches == [Action(is_switch=True, index=0)]
    assert result.nodes_processed > 0


def test_state_value_counts_alive_bonus():
    equal = GameState(make_pokemon(), make_pokemon(), ())
    friendly_fainted = GameState(make_pokemon(hp_percent=0), make_pokemon(), ())
    opponent_fainted = GameState(make_pokemon(), make_pokemon(hp_percent=0), ())

    assert get_state_value(equal) == 0.0
    assert get_state_value(friendly_fainted) == -1.5
    assert get_state_value(opponent_fainted) == 1.5


def test_search_is_deterministic():
    move = make_move(accuracy=0.75)
    state = GameState(
        friendly_pokemon=make_pokemon(moves=(move, make_move(move_type=Type.FIRE))),
        opponent_pokemon=make_pokemon(moves=(move,)),
        friendly_bench=(make_pokemon(),),
    )

    first = get_best_action(state, 1)

    for _ in range(10):
        assert get_best_action(state, 1) == first


def test_earlier_opponent_ko_is_worth_more():
    state = GameState(make_pokemon(), make_pokemon(hp_percent=0), ())
    early = max_node(state, 2, SearchCounter(0))
    late = max_node(state, 0, SearchCounter(0))

    assert early - late == pytest.approx(2 * KO_TEMPO_BONUS)


def test_earlier_own_faint_is_worth_less():
    state = GameState(make_pokemon(hp_percent=0), make_pokemon(), ())
    assert max_node(state, 2, SearchCounter(0)) < max_node(state, 0, SearchCounter(0))


def test_voluntary_switch_is_penalized(monkeypatch):
    move = make_move()
    state = GameState(make_pokemon(moves=(move,)), make_pokemon(moves=(move,)), (make_pokemon(moves=(move,)),))
    switch = Action(is_switch=True, index=0)

    penalty = search.SWITCH_PENALTY
    with_penalty = dict(get_best_action(state, 1).action_values)[switch]
    monkeypatch.setattr(search, "SWITCH_PENALTY", 0.0)
    without = dict(get_best_action(state, 1).action_values)[switch]

    assert without - with_penalty == pytest.approx(penalty)
