import copy
import collections
import functools
import itertools
import logging
from typing import Any

from worlds.AutoWorld import World, WebWorld
from rule_builder.rules import True_, Has
from BaseClasses import Region, ItemClassification, Item, Location, \
    MultiWorld, Tutorial
from worlds.LauncherComponents import Component, components, Type, icon_paths
from NetUtils import SlotType
from Utils import get_fuzzy_results

from . import options as world_options
from . import compat
from . import linklink
from . import specialised
from . import slotdata


logger = logging.getLogger("LinkLink")

if specialised.is_specialised:
    game_name = f"LinkLink: {specialised.linklink.game_name}"
    icon_name = f"linklink_{specialised.linklink.game_name}_icon"
else:
    game_name = "LinkLink"
    icon_name = "linklink_icon"


def launch_client(*args) -> None:
    from . import client
    from worlds.LauncherComponents import launch
    launch(client.launch, name=f"{game_name} Client", args=args)


icon_paths[icon_name] = f"ap:{__name__}/icon.png"
components.append(Component(
    f"{game_name} Client", func=launch_client,
    component_type=Type.CLIENT, supports_uri=True, game_name=game_name,
    icon=icon_name,
    description=(
        f"Cross-game item link client for the specialised {game_name}"
        if specialised.is_specialised else
        f"Cross-game item link client for generic {game_name} and "
        "compatible specialised ones"
    )
))


def _get_all_game_names() -> list[str]:
    from worlds import AutoWorld
    return list(AutoWorld.AutoWorldRegister.world_types.keys())


def _get_all_item_and_group_names(world_name: str) -> list[str]:
    from worlds import AutoWorld
    world_class = AutoWorld.AutoWorldRegister.world_types[world_name]
    return list(set(world_class.item_name_to_id.keys()) |
                set(world_class.item_name_groups.keys()))


def _get_possible_text(name: str, choices: list[str]) -> tuple[str, int]:
    picks = get_fuzzy_results(name, choices, limit=2)
    return picks[0]


class IncompatibleGameException(Exception):
    def __init__(self, player_id: int, player_name: str, game_name: str):
        super().__init__(f"Player {player_name!r} (#{player_id + 1}) "
                         f"Game {game_name!r} "
                         f"(played by {player_name!r} (#{player_id + 1})) "
                         "is incompatible with LinkLink. "
                         "Please remove that game or the LinkLink player.")


class IncompatibleVictimGameException(Exception):
    def __init__(self, player_id: int, player_name: str, game_name: str):
        super().__init__(f"Player {player_name!r} (#{player_id + 1}) "
                         f"Game {game_name!r} "
                         f"(played by {player_name!r} (#{player_id + 1})) "
                         "is incompatible with LinkLink. "
                         "Please remove exclude that player from LinkLink.")


class LinkLinkWebWorld(WebWorld):
    game = game_name

    theme = "grass"

    setup_en = Tutorial(
        "MultiWorld Setup Guide",
        "A guide for setting up LinkLink for MultiWorld.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Neui"],
    )

    tutorials = [setup_en]

    option_groups = world_options.option_groups
    option_presets = world_options.option_presets


class LinkLinkLocation(Location):
    game = game_name


class LinkLinkItem(Item):
    game = game_name


class LinkLink(World):
    """
    LinkLink is a meta-world that combines items from different games into
    one item. This is similar to `item_links` except it works across
    different games.
    """

    game = game_name

    web = LinkLinkWebWorld()

    is_linklink: bool | str = specialised.linklink.game_name \
        if specialised.is_specialised else True
    """Used by linklink to detect specialised LinkLink worlds."""

    options_dataclass = world_options.LinkLinkOptions
    options: world_options.LinkLinkOptions

    location_name_to_id: dict[str, int] = {}
    item_name_to_id: dict[str, int] = {
        "Nothing": 1
    }

    item_name_groups: dict[str, set[str]] = {}
    location_name_groups: dict[str, set[str]] = {}

    if specialised.is_specialised:
        item_name_to_id.update({
            item_name: i + 100
            for i, item_name in enumerate(sorted(specialised.linklink.items))
        })
        item_name_groups["LinkLink"] = set(specialised.linklink.items)
        for item_name, item_info in specialised.linklink.items.items():
            for group_name in item_info.groups:
                item_name_groups.setdefault(group_name, set()).add(item_name)

        for item_name, locations_list in specialised.locations.items():
            for i, locations in enumerate(locations_list, 1):
                for j, location in enumerate(locations, 1):
                    loc_name = f"{item_name} x{i} -> Player {j}"
                    location_name_to_id[loc_name] = location
                    location_name_groups.setdefault(
                        f"{i}x {item_name}", set()).add(loc_name)
                    location_name_groups.setdefault(
                        item_name, set()).add(loc_name)
    else:
        # For adding to the dynamic datapackage
        _new_item_id = 100
        _new_location_id = 100

    if specialised.is_specialised:
        ut_can_gen_without_yaml = True
    else:
        disable_ut = True  # Dynamic datapackage is not supported by UT

    @classmethod
    def _add_item_to_datapackage(cls, item_name: str,
                                 groups: list[str] = []) -> int:
        assert cls.is_linklink is True
        if item_name not in cls.item_name_to_id:
            cls.item_name_to_id[item_name] = cls._new_item_id
            cls._new_item_id += 1
        for group in groups:
            try:
                if type(cls.item_name_groups[group]) is frozenset:
                    # This can happen with 2 LinkLink slots, one of them
                    # already executed datapackage fixup which froze this set
                    cls.item_name_groups[group] = \
                        set(cls.item_name_groups[group])
                cls.item_name_groups[group].add(item_name)
            except KeyError:
                cls.item_name_groups[group] = {item_name}
        return cls.item_name_to_id[item_name]

    @classmethod
    def _add_location_to_datapackage(cls, location_name: str,
                                     groups: list[str] = []) -> int:
        assert cls.is_linklink is True
        if location_name not in cls.location_name_to_id:
            cls.location_name_to_id[location_name] = cls._new_location_id
            cls._new_location_id += 1
        for group in groups:
            try:
                if type(cls.location_name_groups[group]) is frozenset:
                    # This can happen with 2 LinkLink slots, one of them
                    # already executed datapackage fixup which froze this set
                    cls.location_name_groups[group] = \
                        set(cls.location_name_groups[group])
                cls.location_name_groups[group].add(location_name)
            except KeyError:
                cls.location_name_groups[group] = {location_name}
        return cls.location_name_to_id[location_name]

    @classmethod
    def _fixup_datapackage(cls,
                           multiworld: None | MultiWorld = None) -> None:
        assert cls.is_linklink is True
        cls.item_id_to_name.update({
            code: name for name, code in cls.item_name_to_id.items()
        })
        cls.location_id_to_name.update({
            code: name for name, code in cls.location_name_to_id.items()
        })

        cls.item_names = frozenset(cls.item_name_to_id)
        cls.item_name_groups = {
            group_name: frozenset(group_set)
            for group_name, group_set in cls.item_name_groups.items()
        }
        cls.item_name_groups["Everything"] = cls.item_names

        cls.location_names = frozenset(cls.location_name_to_id)
        cls.location_name_groups = {
            group_name: frozenset(group_set)
            for group_name, group_set in cls.location_name_groups.items()
        }
        cls.location_name_groups["Everywhere"] = cls.location_names

        cls.all_item_and_group_names = frozenset(
            cls.item_names | set(cls.item_name_groups))

        if multiworld is not None:
            for player_id in multiworld.get_game_players(cls.game):
                world = multiworld.worlds[player_id]
                world.item_id_to_name = cls.item_id_to_name
                world.location_id_to_name = cls.location_id_to_name
                world.item_names = cls.item_names
                world.item_name_groups = cls.item_name_groups
                world.location_names = cls.location_names
                world.location_name_groups = cls.location_name_groups
                world.all_item_and_group_names = cls.all_item_and_group_names

        from worlds import network_data_package
        network_data_package["games"][cls.game] = cls.get_data_package_data()

    def __init__(self, multiworld: "MultiWorld", player: int) -> None:
        super().__init__(multiworld, player)
        self.victims: list[int] = []
        """Player IDs whose items will be linklinked"""
        self._is_ut = getattr(self.multiworld, "generation_is_fake", False)
        """True means we are being run under Universal Tracker."""
        self.linklink: linklink.LinkLink = linklink.LinkLink()
        """Linklink data, which items from what games are linked together."""
        self.root_region = Region("Menu", self.player, self.multiworld)
        """Beginning region for AP to use."""
        self.item_regions: dict[str, list[Region]] = {}
        """Each item stage gets its own region for easier logic."""
        self.linklink_is_last = False
        """Whenever this LinkLink world is the last LinkLink player."""
        self.ut_linklink_ids: dict[int, list[list[int]]] = {}
        self._specialised = specialised.is_specialised

    @property
    def _log_prefix(self) -> str:
        player_name = self.multiworld.get_player_name(self.player)
        return f"[{player_name} #{self.player}]"

    def _player_is_linklink(self, player_id: int) -> bool:
        world = self.multiworld.worlds[player_id]
        return hasattr(world, "is_linklink") and bool(world.is_linklink)

    def _player_is_specialised_linklink(self, player_id: int) -> bool:
        world = self.multiworld.worlds[player_id]
        return hasattr(world, "is_linklink") \
            and type(getattr(world, "is_linklink", False)) is str

    def _check_if_this_is_last_linklink(self) -> bool:
        """Checks whenever this LinkLink is the last one in the world."""
        return max(player_id
                   for player_id in self.multiworld.player_ids
                   if self._player_is_linklink(player_id)) == self.player

    def _check_if_this_is_last_specialised_linklink(self) -> bool:
        """
        Checks whenever this specialised LinkLink
        is the last one in the world.
        """
        if not self._specialised:
            return False
        current = self.player
        for player_id in self.multiworld.player_ids:
            world = self.multiworld.worlds[player_id]
            if world.game == self.game:
                current = max(current, world.player)
        return current == self.player

    def _get_linklink_data(self) -> linklink.LinkLink:
        if specialised.is_specialised:
            # TODO: Merge with YAML
            return copy.deepcopy(specialised.linklink)
        else:
            return linklink.LinkLink.from_data(
                self.options.link_link_data.value)

    def _check_for_unknown_items(self) -> dict[str, list[str] | None]:
        """Finds unknown items names that are not in the game datapackage."""
        from worlds import AutoWorld
        world_types: dict[str, World] = AutoWorld.AutoWorldRegister.world_types
        ret: dict[str, list[str] | None] = {}
        for game_name in self.linklink.get_all_games():
            if game_name not in world_types:
                ret[game_name] = None  # Mark we couldn't check it
                continue
            all_specified_items = self.linklink.get_all_game_items(game_name)
            all_game_items = set(_get_all_item_and_group_names(game_name))
            unknown_items = list(all_specified_items - all_game_items)
            if unknown_items:
                ret[game_name] = unknown_items
        return ret

    if specialised.is_specialised:
        @classmethod
        def interpret_slot_data(self, slot_data: dict[str, Any]
                                ) -> dict[str, Any]:
            # For Universal Tracker
            return slot_data

    def generate_early(self) -> None:
        self.linklink = self._get_linklink_data()

        if self._is_ut:
            re_gen_passthrough = getattr(self.multiworld,
                                         "re_gen_passthrough", {})
            if not re_gen_passthrough or self.game not in re_gen_passthrough:
                return
            slot_data: dict[str, Any] = re_gen_passthrough[self.game]
            try:
                sd = slotdata.SlotData.from_slot_data(slot_data)
            except slotdata.InvalidSlotDataVersionException:
                raise  # TODO: Better error message like client
            except slotdata.InvalidSlotDataException:
                raise  # TODO: Better error message like client
            self.ut_linklink_ids = sd.linklink_ids
            # TODO: Verify ids?
            return

        self.linklink_is_last = self._check_if_this_is_last_linklink()
        self.specialised_linklink_is_last = \
            self._check_if_this_is_last_specialised_linklink()

        if not self._specialised:
            for item_name, item_info in self.linklink.items.items():
                if item_name == "Nothing":
                    raise Exception(f"LinkLink Item {item_name} is already "
                                    "used for filler. "
                                    "Use a different name instead.")
                self._add_item_to_datapackage(
                    item_name, ["LinkLink"] + item_info.groups)
            self._fixup_datapackage()

        # TODO: Maybe switch this to generic world_type thingy?
        for player_id in self.multiworld.player_ids:
            player_game = self.multiworld.worlds[player_id]
            self.linklink.expand_with_groups(player_game.game,
                                             player_game.item_name_groups)

        if not self._specialised or self.specialised_linklink_is_last:
            all_game_names = _get_all_game_names()
            for game_name, unknown in sorted(
                    self._check_for_unknown_items().items()):
                if unknown is None:
                    name, pct = _get_possible_text(game_name, all_game_names)
                    maybe = ""
                    if pct >= 70:
                        maybe = f"; Maybe {name!r} ({pct}% sure)?"
                    logger.info("%s Could not verify for unknown items "
                                "for unknown game %r%s",
                                self._log_prefix, game_name, maybe)
                else:
                    unknown.sort()
                    logger.info("%s Unknown item names for game %r: %s",
                                self._log_prefix, game_name,
                                ", ".join(map(repr, unknown)))
                    all_items = _get_all_item_and_group_names(game_name)
                    for item_name in unknown:
                        name, pct = _get_possible_text(item_name, all_items)
                        if pct < 70:
                            continue
                        logger.info("%s For %r: maybe %r (%i%% sure)?",
                                    self._log_prefix, item_name, name, pct)

        for player_id in self.multiworld.player_ids:
            game_name = self.multiworld.worlds[player_id].game
            if compat.is_incompatible_game(game_name):
                raise IncompatibleGameException(
                    player_id, self.multiworld.get_player_name(player_id),
                    game_name)

        listed_victims = set(
            self.multiworld.world_name_lookup[listed_victim]
            # TODO: Verify how to access list
            for listed_victim in self.options.victims
        )
        if self.options.victims_type == "only":
            self.victims = list(listed_victims)
        elif self.options.victims_type == "excluded":
            # TODO: Use set operations?
            self.victims = [player_id
                            for player_id in self.multiworld.player_ids
                            if player_id not in listed_victims]
        else:
            raise Exception("Internal Error: Unhandled option victims_type: "
                            f"{self.options.victims_type}")
        self.victims.sort()

        try:
            # Delete ourselves in case the player forgot to add this slot to be
            # excluded, like using "excluded" with no victims, so everyone.
            self.victims.remove(self.player)
        except ValueError:
            pass

        # Remove victims whose game doesn't appear at all so that
        # the incompatible victim game check isn't too overzealous.
        all_games = self.linklink.get_all_games()
        self.victims = [player_id
                        for player_id in self.victims
                        if self.multiworld.worlds[player_id].game in all_games]

        logger.debug(f"{self._log_prefix} Victims: " + str(
            [self.multiworld.get_player_name(player_id)
             for player_id in self.victims]))

        for player_id in self.victims:
            game_name = self.multiworld.worlds[player_id].game
            if compat.is_incompatible_victim_game(game_name) \
                    or self._player_is_linklink(player_id):
                raise IncompatibleVictimGameException(
                    player_id, self.multiworld.get_player_name(player_id),
                    game_name)

        if self.options.spectator_slot.value:
            logger.info(f"{self._log_prefix} Marking as a spectator slot")
            self.multiworld.player_types[self.player] = SlotType.spectator

    def create_regions(self) -> None:
        self.multiworld.regions.append(self.root_region)
        for item_name, item_info in self.linklink.items.items():
            self.item_regions[item_name] = [
                Region(f"Have {i + 1}x {item_name}",
                       self.player, self.multiworld)
                for i in range(item_info.count)
            ]
        # self.item_regions are connected later as needed.
        if self._is_ut:
            for item_id, locations_list in self.ut_linklink_ids.items():
                item_name = self.item_id_to_name[item_id]
                item_regions = self.item_regions[item_name]
                for i, locations in enumerate(locations_list):
                    item_region = item_regions[i]
                    item_region.locations.extend([
                        LinkLinkLocation(
                            self.player,
                            self.location_id_to_name[location_id],
                            location_id, item_region)
                        for location_id in locations])

                if item_regions:
                    self.root_region.connect(item_regions[0],
                                             f"1x {item_name}",
                                             Has(item_name, 1))
                for i, pair_regions in enumerate(
                        itertools.pairwise(item_regions), 2):
                    left, right = pair_regions
                    left.connect(right, f"{i}x {item_name}", Has(item_name, i))

    def set_rules(self) -> None:
        # We can always goal so it works properly with minimal accessibility.
        # The client provides a way to goal the slot manually get the feeling
        # of satisfaction of having every world be goaled.
        # TODO: Maybe have some goal logic when all items were received
        #       on full accessibility?
        self.set_completion_rule(True_())

    def create_items(self) -> None:
        # We create items depending on other worlds items, so we can't really
        # do it here, since the victim world may not have created items yet.
        # TODO: Maybe add an option to always pre-add all items?
        if self._is_ut:
            self.multiworld.itempool.extend(itertools.chain.from_iterable(
                (self.create_linklink_item(
                    self.item_id_to_name[item_id])
                 for _ in range(len(locs_list)))
                for item_id, locs_list in self.ut_linklink_ids.items()
            ))

    def get_filler_item_name(self) -> str:
        return "Nothing"

    def create_item(self, name: str) -> LinkLinkItem:
        item_id = self.item_name_to_id[name]
        if name == "Nothing":
            return LinkLinkItem("Nothing",
                                ItemClassification.filler,
                                item_id,
                                self.player)
        elif name in self.linklink.items:
            return self.create_linklink_item(name)
        else:
            raise Exception(f"Someone tried to create unknown item {name!r} "
                            f"for LinkLink player #{self.player} "
                            f"({self.multiworld.get_player_name(self.player)})"
                            )

    def create_placeholder_item(self) -> LinkLinkItem:
        return self.create_item("Nothing")

    def _is_placeholder_item(self, item: Item) -> bool:
        return item.player == self.player and \
            not item.is_event and \
            item.name == "Nothing"

    def create_linklink_item(self, linklink_item_name: str) -> LinkLinkItem:
        item = LinkLinkItem(linklink_item_name,
                            ItemClassification.progression,
                            self.item_name_to_id[linklink_item_name],
                            self.player)
        item_info = self.linklink.items[linklink_item_name]
        if item_info.deprioritized:
            item.classification |= ItemClassification.deprioritized
        if item_info.trap:
            item.classification |= ItemClassification.trap
        if item_info.skip_balancing:
            item.classification |= ItemClassification.skip_balancing
        if item_info.useful:
            item.classification |= ItemClassification.useful
        return item

    def _get_game_filler_item(self, player_id: int) -> Item | None:
        """
        Returns a filler item instance from the given player id.
        The filler items in the linklink data will have priority.
        """
        player_world = self.multiworld.worlds[player_id]

        fillers = self.linklink.filler.get(player_world.game)
        if fillers is not None:
            try:
                if type(fillers) is dict:
                    items, weights = zip(*fillers.items())
                    item_name = self.random.choice(items, weights=weights)
                elif type(fillers) is list:
                    item_name = self.random.choice(fillers)
                else:
                    raise Exception(f"Unknown filler type {type(fillers)}")
            except IndexError:
                return None  # No replacement
        elif compat.game_has_unsafe_get_filler_item_name(player_world.game):
            item_name = compat.roll_unsafe_filler_item_name(
                player_world.game, self.random)
        elif player_world.__class__.get_filler_item_name == \
                World.get_filler_item_name:
            # The default implementation uses any item, which is usually what
            # is not expected, so just use "our" filler.
            return None
        else:
            item_name = player_world.get_filler_item_name()
        return player_world.create_item(item_name)

    def _add_game_item(self, linklink_item: str, num: int, item: Item
                       ) -> None | LinkLinkLocation:
        if self._specialised:
            locs_list = specialised.locations[linklink_item]
            if len(locs_list) <= num - 1:
                logger.debug(f"{self._log_prefix} _add_game_item "
                             f"{len(locs_list)=} <= {num - 1=}")
                return None
            locs = locs_list[num - 1]
            curr = len(self.item_regions[linklink_item][num - 1].locations)
            if curr >= len(locs):
                logger.debug(f"{self._log_prefix} _add_game_item "
                             f"{curr=} >= {len(locs)=}")
                return None
            loc_name = f"{linklink_item} x{num} -> Player {curr + 1}"
            assert loc_name not in [
                loc.name
                for loc in self.item_regions[linklink_item][num - 1].locations
            ]
            loc = LinkLinkLocation(self.player, loc_name,
                                   self.location_name_to_id[loc_name],
                                   self.item_regions[linklink_item][num - 1])
        else:
            player_name = self.multiworld.get_player_name(item.player)
            loc_name = f"{linklink_item} x{num} -> {player_name}"
            loc = LinkLinkLocation(self.player, loc_name,
                                   self._add_location_to_datapackage(loc_name),
                                   self.item_regions[linklink_item][num - 1])
        loc.place_locked_item(item)
        self.item_regions[linklink_item][num - 1].locations.append(loc)
        return loc

    def pre_fill(self) -> None:
        if self._is_ut:
            return
        # Hopefully every game has already created their items.
        self._linklink_with_log()
        if __debug__:
            import Utils
            Utils.visualize_regions(
                self.root_region,
                self.multiworld.get_file_safe_player_name(self.player)
                + ".puml"
            )

    def _linklink_with_log(self) -> None:
        logger.info(f"{self._log_prefix} Executing LinkLink logic")
        import time
        begin = time.time()
        self._linklink()
        end = time.time()
        diff = end - begin
        logger.info(f"{self._log_prefix} Took {diff:.3f}s")

    def _linklink(self) -> None:
        help_too_few_locations_per_item: set[str] = set()
        help_few_lpi_max: dict[str, list[int]] = {
            linklink_item_name: [0] * item_info.count
            for linklink_item_name, item_info in self.linklink.items.items()}
        num_taken = collections.Counter()
        filler_indicies: list[int] = []

        for player_id in self.victims:
            game_name = self.multiworld.worlds[player_id].game
            logger.debug("%s Now linklink-ing %s #%i",
                         self._log_prefix,
                         self.multiworld.get_player_name(player_id),
                         player_id + 1)

            all_linklink_game_item_names = \
                self.linklink.get_all_game_items(game_name)
            game_item_map: dict[str, list[linklink.GameItemMapEntry]] = {}
            for i, item in enumerate(self.multiworld.itempool):
                if item.player != player_id \
                        or item.name not in all_linklink_game_item_names \
                        or item.is_event:
                    continue
                entry = linklink.GameItemMapEntry(itempool_index=i,
                                                  item_name=item.name)
                try:
                    game_item_map[item.name].append(entry)
                except KeyError:
                    game_item_map[item.name] = [entry]

            worker = linklink.LinkLinkWork(
                game_name,
                self.multiworld.get_player_name(player_id),
                self.linklink,
                game_item_map,
                self.random
            )

            taken_items: dict[str, list[linklink.GameItemMapEntry]] = {}
            for link_item_name, item_info in sorted(
                self.linklink.items.items(),
                    key=lambda x: (-x[1].priority, x[0])):
                if game_name not in item_info.games or item_info.disabled:
                    continue
                taken_items[link_item_name] = worker.take_items_for(
                    link_item_name)

            for linklink_item_name, items in taken_items.items():
                failed_to_add = False
                for i, i_and_item in enumerate(items):
                    pool_index, item_name = i_and_item
                    item = self.multiworld.itempool[pool_index]
                    assert item.name == item_name
                    assert not item.is_event
                    assert item.player == player_id
                    if self._add_game_item(linklink_item_name,
                                           i + 1, item) is None:
                        failed_to_add = True  # Suppress message
                        if not failed_to_add:
                            logger.info(
                                "%s Too few locations_per_item for"
                                "%ix %s to add %r, ignoring excess item.",
                                self._log_prefix,
                                i + 1, linklink_item_name, item)
                        help_too_few_locations_per_item.add(linklink_item_name)
                    else:
                        logger.debug(
                            "%s Replacing pool[%i]=%r with a placeholder item",
                            self._log_prefix,
                            pool_index, self.multiworld.itempool[pool_index])
                        num_taken[item.player] += 1
                        filler_indicies.append(pool_index)
                        self.multiworld.itempool[pool_index] = \
                            self.create_placeholder_item()

                    help_few_lpi_max[linklink_item_name][i] += 1

            logger.debug("%s Taken items for %s #%i: %r",
                         self._log_prefix,
                         self.multiworld.get_player_name(player_id),
                         player_id + 1,
                         taken_items)

        if not self._specialised:
            self._fixup_datapackage()

        for linklink_item in sorted(help_too_few_locations_per_item):
            logger.info("%s For %s try increasing to locations_per_item: %i",
                        self._log_prefix,
                        linklink_item,
                        max(help_few_lpi_max[linklink_item]))

        items_to_create: list[LinkLinkItem] = []
        for item_name, regions in self.item_regions.items():
            regions[:] = [region for region in regions if region.locations]
            if regions:
                logger.debug(f"{self._log_prefix} Connecting " + str(regions))
                self.root_region.connect(regions[0],
                                         f"1x {item_name}",
                                         Has(item_name, 1))
            for i, pair_regions in enumerate(itertools.pairwise(regions), 2):
                left, right = pair_regions
                left.connect(right, f"{i}x {item_name}", Has(item_name, i))
            for i, region in enumerate(regions):
                items_to_create.append(self.create_linklink_item(item_name))

        if len(items_to_create) > len(filler_indicies):
            raise Exception("Internal error: "
                            "We replaced too few of our items. Leftover: "
                            + str(items_to_create))

        for linklink_item in items_to_create:
            pool_index = filler_indicies.pop()
            assert self._is_placeholder_item(
                self.multiworld.itempool[pool_index])
            self.multiworld.itempool[pool_index] = linklink_item

        logger.debug("%s Filler weights: %s", self._log_prefix, num_taken)
        filler_players, filler_weights = zip(*num_taken.items())
        for pool_index in filler_indicies:
            assert self._is_placeholder_item(
                self.multiworld.itempool[pool_index])
            try:
                player_id = self.random.choices(filler_players,
                                                weights=filler_weights)[0]
            except IndexError:
                break  # No weights, no game fillers
            item = self._get_game_filler_item(player_id)
            if item is not None:
                logger.debug(
                    "%s Replacing pool[%i]=%r with game filler item: %r",
                    self._log_prefix,
                    pool_index, self.multiworld.itempool[pool_index], item)
                self.multiworld.itempool[pool_index] = item
            else:
                logger.debug(
                    "%s Replacing pool[%i]=%r with game filler item FAILED "
                    "(Player %s)",
                    self._log_prefix,
                    pool_index, self.multiworld.itempool[pool_index],
                    player_id + 1)

    def fill_slot_data(self) -> dict[str, Any]:
        linklink_ids: dict[int, list[list[int]]] = {}
        for linklink_item_name, item_regions in self.item_regions.items():
            item_id = LinkLink.item_name_to_id[linklink_item_name]
            loc_ids = []
            for item_region in item_regions:
                if not item_region.locations:
                    break
                loc_ids.append([loc.address
                                for loc in item_region.locations
                                if not loc.is_event])
            linklink_ids[item_id] = loc_ids

        return slotdata.SlotData(
            accessibility=self.options.accessibility.value,
            game_name=(self.linklink.game_name if self._specialised else None),
            linklink_ids=linklink_ids,
        ).to_slot_data()
