"""
Handling about the linklink schema.
"""

import collections
import collections.abc
import copy
import dataclasses
import itertools
import typing


class InvalidLinkLinkSchemaException(Exception):
    pass


@dataclasses.dataclass
class GameItemEntry:
    items: list[str] = dataclasses.field(default_factory=list)
    """List of items to consider in this group."""
    shuffle: bool = False
    """
    Whenever to process them sequentially greedy (False),
    or to pick a random item within the group.
    """
    take_max: int | None = None
    """
    How many items to take at max.
    None means no limit.
    """

    def __copy__(self) -> "GameItemEntry":
        return dataclasses.replace(self)

    def __deepcopy__(self, memo) -> "GameItemEntry":
        return dataclasses.replace(
            self,
            items=copy.deepcopy(self.items, memo),
        )

    @classmethod
    def from_data(cls, data) -> "GameItemEntry":
        if type(data) is str:
            return cls(items=[data], shuffle=False)
        elif type(data) is list:
            for i, elem in enumerate(data):
                if type(elem) is not str:
                    raise InvalidLinkLinkSchemaException(
                        "Expected GameItemEntry list entries to be str only, "
                        f"but got {type(elem)} at index {i}")
            return cls(items=data, shuffle=True)
        elif type(data) is dict:
            for i, elem in enumerate(data["items"]):
                if type(elem) is not str:
                    raise InvalidLinkLinkSchemaException(
                        "Expected GameItemEntry dict items to be str only, "
                        f"but got {type(elem)} at index {i}")
            return cls(items=data["items"],
                       shuffle=data.get("shuffled", False),
                       take_max=data.get("take_max", None),
                       )
        raise InvalidLinkLinkSchemaException(
            "Expected GameItemEntry to be a str, list or dict, "
            f"but got {type(data)}")

    def expand_with_groups(self, item_groups: dict[str, list[str]]) -> None:
        items = []
        for item in self.items:
            if item in item_groups:
                for inner_item in sorted(item_groups[item]):
                    if inner_item not in items:
                        items.append(inner_item)
            else:
                items.append(item)
        self.items[:] = items


@dataclasses.dataclass
class GameItemInfo:
    game: str
    items: list[GameItemEntry] = dataclasses.field(default_factory=list)

    def __copy__(self) -> "GameItemInfo":
        return dataclasses.replace(self)

    def __deepcopy__(self, memo) -> "GameItemInfo":
        return dataclasses.replace(
            self,
            items=copy.deepcopy(self.items, memo),
        )

    @classmethod
    def from_data(cls, key: str, data) -> "GameItemInfo":
        ret = cls(game=key)
        for entry in data:
            ret.items.append(GameItemEntry.from_data(entry))
        pass  # TODO
        return ret

    def get_all_game_items(self) -> set[str]:
        return set(itertools.chain.from_iterable(
            game_item_entry.items
            for game_item_entry in self.items
        ))

    def expand_with_groups(self, item_groups: dict[str, list[str]]) -> None:
        for item in self.items:
            item.expand_with_groups(item_groups)


@dataclasses.dataclass
class ItemInfo:
    count: int = 100
    """How many of the LinkLink item appears max."""
    locations_per_item: None | int = None
    """
    How many locations per item count should be reserved.
    Overwrites locations_per_item from the main LinkLink struct.
    Only used in the specialised mode.
    """
    games: dict[str, GameItemInfo] = dataclasses.field(default_factory=dict)
    disabled: bool = False
    """If True, then this item will not exists."""
    deprioritized: bool = False
    """Will not be considered for priority locations."""
    useful: bool = False
    """Especially useful items."""
    trap: bool = False
    """Harmful items."""
    skip_balancing: bool = False
    """Will not be moved by progression balancing."""
    groups: list[str] = dataclasses.field(default_factory=list)
    """
    Item groups the LinkLink item will be.
    Their location will also be in the same group name.
    The "LinkLink" group is always included.
    """
    priority: int = 0
    """
    Higher priority will be processed first.
    """

    def __copy__(self) -> "ItemInfo":
        return dataclasses.replace(self)

    def __deepcopy__(self, memo) -> "ItemInfo":
        return dataclasses.replace(
            self,
            games=copy.deepcopy(self.games, memo),
            groups=copy.deepcopy(self.groups, memo),
        )

    @classmethod
    def from_data(cls, data: dict) -> "ItemInfo":
        ret = cls()
        ret.count = int(data.get("count", ret.count))
        ret.locations_per_item = data.get("locations_per_item",
                                          ret.locations_per_item)
        ret.disabled = data.get("disabled", ret.disabled)
        ret.deprioritized = bool(data.get("deprioritized", ret.deprioritized))
        ret.useful = bool(data.get("useful", ret.useful))
        ret.trap = bool(data.get("trap", ret.trap))
        ret.skip_balancing = bool(
            data.get("skip_balancing", ret.skip_balancing))
        ret.groups = data.get("groups", ret.groups)
        ret.priority = int(data.get("priority", ret.priority))
        ret.games = {
            game_name: GameItemInfo.from_data(game_name, inner_data)
            for game_name, inner_data in data.get("games", {}).items()
        }
        return ret

    def get_all_game_items_for(self, game_name: str) -> set[str]:
        try:
            game_item_info = self.games[game_name]
        except KeyError:
            return set()
        else:
            return game_item_info.get_all_game_items()

    def expand_with_groups(self, game_name: str,
                           item_groups: dict[str, list[str]]) -> None:
        if game_name in self.games:
            self.games[game_name].expand_with_groups(item_groups)


@dataclasses.dataclass
class LinkLink:
    """
    Root of the `link_link_data` option.
    """

    version: int = 1
    """Version of the data schema."""
    game_name: str = "Unnamed"
    """Game name when using specialised mode."""
    locations_per_item: int = 10
    """
    How many locations to use per LinkLink item.
    Can be overwritten per item.
    The real location count will be multiplied by the count of the item.
    Only used in the specialised mode.
    """
    items: dict[str, ItemInfo] = dataclasses.field(default_factory=dict)
    """All items and what they unlock."""
    filler: dict[str, list[str] | dict[str, int]] = dataclasses.field(
        default_factory=dict)
    """All filler items to use."""
    players: dict[str, dict[str, ItemInfo]] = dataclasses.field(
        default_factory=dict)
    """Per player item configuration."""

    def __copy__(self) -> "LinkLink":
        return dataclasses.replace(self)

    def __deepcopy__(self, memo) -> "LinkLink":
        return dataclasses.replace(
            self,
            items=copy.deepcopy(self.items, memo),
            filler=copy.deepcopy(self.filler, memo),
        )

    @classmethod
    def from_data(cls, data: dict) -> "LinkLink":
        ret = cls()
        if "version" not in data:
            raise InvalidLinkLinkSchemaException(
                "Missing version data. You probably want to add "
                f"\"version\": {ret.version} to the linklink.")
        if type(data["version"]) is not int:
            raise InvalidLinkLinkSchemaException(
                "Invalid version data, it must be an integer number."
                f"You probably want to set \"version\": {ret.version}")
        ret.version = data.get("version", ret.version)
        if ret.version < 0:
            raise InvalidLinkLinkSchemaException(
                f"LinkLink version can't be negative, but got {ret.version}")
        if ret.version > 1:
            raise InvalidLinkLinkSchemaException(
                f"Unsupported LinkLink version {ret.version}, "
                f"supported version is: 1")

        ret.game_name = data.get("game_name", ret.game_name)
        if type(ret.game_name) is not str:
            raise InvalidLinkLinkSchemaException(
                "game_name must be a string (text), but found of type "
                f"{type(ret.game_name)}. Did you maybe forget \"...\"?")
        if ret.game_name == "":
            raise InvalidLinkLinkSchemaException(
                "game_name must not be empty")

        ret.locations_per_item = data.get("locations_per_item",
                                          ret.locations_per_item)
        if type(ret.locations_per_item) is not int:
            raise InvalidLinkLinkSchemaException(
                "global locations_per_item must be an integer, "
                f"but found of type {type(ret.locations_per_item)}")
        if ret.locations_per_item < 0:
            raise InvalidLinkLinkSchemaException(
                "global locations_per_item can't be negative, "
                f"but got {ret.locations_per_item}")

        # TODO
        ret.items = {
            item_name: ItemInfo.from_data(inner_data)
            for item_name, inner_data in data.get("items", {}).items()
        }
        # TODO: Type check filler
        ret.filler = data.get("filler", {})
        for game_name, items in ret.filler.items():
            # TODO: Maybe remove this check? So that it means use LinkLink filler
            if len(items) == 0:
                raise InvalidLinkLinkSchemaException(
                    f"No filler items for game {game_name:r} "
                    "were specified, but at least 1 is required.")
        return ret

    def get_all_game_items(self, game_name: str) -> set[str]:
        ret = set()
        for item_info in self.items.values():
            if game_name in item_info.games:
                ret |= item_info.games[game_name].get_all_game_items()
        return ret

    def get_all_games(self) -> set[str]:
        ret = set(itertools.chain.from_iterable(
            item_info.games.keys()
            for item_info in self.items.values()
        ))
        return ret

    def expand_with_groups(self, game_name: str,
                           item_groups: dict[str, list[str]]) -> None:
        for item_info in self.items.values():
            item_info.expand_with_groups(game_name, item_groups)


class GameItemMapEntry(typing.NamedTuple):
    itempool_index: int
    item_name: str

    def __str__(self) -> str:
        return f"({self.itempool_index}) {self.item_name}"

    def __repr__(self) -> str:
        return f"({self.itempool_index}, {self.item_name})"


class LinkLinkWorkTaker:
    """
    Self-contained implementation that implements logic of taking
    items with a given GameItemEntry.
    """

    def __init__(self, work: "LinkLinkWork",
                 game_item_info: GameItemInfo,
                 game_item_entry: GameItemEntry,
                 taken: list[GameItemMapEntry],
                 sub_count: int = 0,
                 take_max: None | int = None
                 ):
        self.work = work
        self.game_item_info = game_item_info
        self.game_item_entry = game_item_entry
        self.taken = taken
        """List of what has been taken (will be appended to):"""
        self.sub_count = sub_count
        """How many we have already taken."""
        self.take_max = take_max \
            if take_max is not None \
            else game_item_entry.take_max
        """How much we are allowed to take."""
        self.sub_game_item_map = self.work._get_game_item_map_subset(
                self.game_item_entry.items)
        assert self.sub_count >= 0
        assert self.take_max is None or self.take_max >= 0

    def _take(self, item_name: str) -> GameItemMapEntry:
        taken = self.sub_game_item_map[item_name].pop()
        self.taken.append(taken)
        self.sub_count += 1
        if not self.sub_game_item_map[item_name]:
            del self.sub_game_item_map[item_name]
        return taken

    def run(self):
        if self.game_item_entry.shuffle:
            self.run_shuffled()
        else:
            self.run_sequential_greedy()

    def run_sequential_greedy(self):
        while self.sub_game_item_map \
                and self.sub_count != self.take_max:
            for to_take_name in self.game_item_entry.items:
                if to_take_name not in self.sub_game_item_map:
                    continue
                while self.sub_game_item_map \
                        and self.sub_count != self.take_max \
                        and to_take_name in self.sub_game_item_map:
                    self._take(to_take_name)

    def run_shuffled(self):
        while self.sub_game_item_map \
                and self.sub_count != self.take_max:
            items = list(self.game_item_entry.items)
            self.work.random.shuffle(items)
            for to_take_name in items:
                if to_take_name not in self.sub_game_item_map:
                    continue
                self._take(to_take_name)
                break


class LinkLinkWork:
    """
    Implements the core LinkLink logic.
    """

    def __init__(self, game_name: str, player_name: str,
                 linklink: LinkLink,
                 game_item_map: dict[str, list[GameItemMapEntry]],
                 random
                 ):
        self.game_name = game_name
        self.player_name = player_name
        self.linklink = linklink
        self.game_item_map = game_item_map
        self.taken_items: dict[str, list[GameItemMapEntry]] = {}
        self.random = random

    def _get_game_item_map_subset(self,
                                  item_names: collections.abc.Container[str]
                                  ) -> dict[str, list[GameItemMapEntry]]:
        return {item_name: items
                for item_name, items in self.game_item_map.items()
                if item_name in item_names and items}

    def take_items_for(self, linklink_item_name: str
                       ) -> list[GameItemMapEntry]:
        assert linklink_item_name in self.linklink.items
        item_info = self.linklink.items[linklink_item_name]
        if self.game_name not in item_info.games:
            return []
        game_item_info = item_info.games[self.game_name]
        if linklink_item_name in self.taken_items:
            raise Exception("Internal Error: Tried to take already "
                            f"taken items for {linklink_item_name}")
        taken_items: list[GameItemMapEntry] = []
        self.taken_items[linklink_item_name] = taken_items

        for game_item_entry in game_item_info.items:
            take_max = min(
                item_info.count - len(taken_items),
                game_item_entry.take_max
                if game_item_entry.take_max is not None else item_info.count,
            )
            if take_max <= 0:
                break
            taker = LinkLinkWorkTaker(
                self,
                game_item_info,
                game_item_entry,
                taken_items,
                sub_count=0,
                take_max=take_max
            )
            taker.run()

        return taken_items
