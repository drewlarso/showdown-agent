from dataclasses import dataclass

from agent.engine.mechanics import get_damage_percent
from agent.engine.simulate import (
    get_friendly_actions,
    get_usable_move_indices,
    has_anyone_fainted,
    simulate_switch,
    simulate_turn,
)
from agent.engine.state import Action, GameState, PokemonState, load_game_state

ALIVE_BONUS = 0.5
DAMAGE_FLOOR = 0.05
KO_TEMPO_BONUS = 0.2
SWITCH_PENALTY = 0.2


@dataclass(frozen=True)
class SearchResult:
    action: Action | None
    action_values: list[tuple[Action, float]]
    nodes_processed: int


@dataclass
class SearchCounter:
    nodes_processed: int


def search_python(state_json: str, depth: int) -> SearchResult:
    return get_best_action(load_game_state(state_json), depth)


def get_best_action(state: GameState, depth: int) -> SearchResult:
    counter = SearchCounter(0)
    action_values = get_action_values(state, depth, counter)

    best_action = None
    best_value = float("-inf")
    for action, value in action_values:
        if value > best_value:
            best_action = action
            best_value = value

    return SearchResult(
        action=best_action,
        action_values=action_values,
        nodes_processed=counter.nodes_processed,
    )


def get_action_values(state: GameState, depth: int, counter: SearchCounter) -> list[tuple[Action, float]]:
    action_values: list[tuple[Action, float]] = []

    for action in get_friendly_actions(state):
        if action.is_switch and state.friendly_pokemon.hp_percent <= 0:
            switched_state = simulate_switch(state, action.index)
            value = max_node(switched_state, depth, counter)
        else:
            value = chance_node(state, action, depth, counter)
            if action.is_switch:
                value -= SWITCH_PENALTY

        action_values.append((action, value))

    return action_values


def chance_node(state: GameState, friendly_action: Action, depth: int, counter: SearchCounter) -> float:
    weighted_value = 0.0
    total_weight = 0.0

    opponent = state.opponent_pokemon
    for move_index in get_usable_move_indices(opponent):
        opponent_move = opponent.moves[move_index]
        damage = get_damage_percent(opponent, state.friendly_pokemon, opponent_move)
        move_weight = opponent_move.prior * (damage + DAMAGE_FLOOR)

        for outcome_probability, next_state in simulate_turn(state, friendly_action, move_index):
            next_value = max_node(next_state, depth - 1, counter)
            weighted_value += move_weight * outcome_probability * next_value

        total_weight += move_weight

    assert total_weight > 0
    return weighted_value / total_weight


def max_node(state: GameState, depth: int, counter: SearchCounter) -> float:
    counter.nodes_processed += 1

    if depth <= 0 or has_anyone_fainted(state):
        return get_state_value(state) + get_tempo_bonus(state, depth)

    action_values = get_action_values(state, depth, counter)
    if not action_values:
        return get_state_value(state)

    return max(value for _, value in action_values)


def get_state_value(state: GameState) -> float:
    friendly_value = get_pokemon_value(state.friendly_pokemon)
    for pokemon_state in state.friendly_bench:
        friendly_value += get_pokemon_value(pokemon_state)

    return friendly_value - get_pokemon_value(state.opponent_pokemon)


def get_pokemon_value(state: PokemonState) -> float:
    if state.hp_percent <= 0:
        return 0.0
    return state.hp_percent + ALIVE_BONUS


def get_tempo_bonus(state: GameState, depth: int):
    if depth <= 0:
        return 0.0
    sign = 0
    if state.opponent_pokemon.hp_percent <= 0:
        sign += 1
    if state.friendly_pokemon.hp_percent <= 0:
        sign -= 1
    return KO_TEMPO_BONUS * depth * sign
