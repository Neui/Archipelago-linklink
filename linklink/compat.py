

unsafe_get_filler_item_name: dict[str, list[str]] = {
    # "Game Name": ["Filler Item 1", "Filler Item 2"],
    # TODO
}
"""
These games have a broken get_filler_item_name() function.
As such, we fix these by making our own one.
"""


def roll_unsafe_filler_item_name(game_name: str, random) -> str:
    return random.choice(unsafe_get_filler_item_name[game_name])


def game_has_unsafe_get_filler_item_name(game_name: str) -> bool:
    return game_name in unsafe_get_filler_item_name


incompatible_victim_games: list[str] = [
    "Manual_LinkLink_Nicopopxd",
    "Manual_LinkLink_Silasary",
]
"""
These game names are just incompatible when specified as a victim game.
"""


def is_incompatible_victim_game(game_name: str) -> bool:
    return game_name in incompatible_victim_games


incompatible_games: list[str] = [
    # TODO
]
"""
These games are simply incompatible with this world.
When one of these games are in the current multiworld, we refuse.
"""


def is_incompatible_game(game_name: str) -> bool:
    return game_name in incompatible_games
