import collections
import dataclasses

from Options import Accessibility


class InvalidSlotDataException(Exception):
    pass


class InvalidSlotDataVersionException(InvalidSlotDataException):
    pass


SUPPORTED_ACCESSIBILITY = (Accessibility.option_full,
                           Accessibility.option_minimal)


@dataclasses.dataclass
class SlotData:
    version: int = 1
    """Slot data version."""
    linklink_ids: dict[int, list[list[int]]] = dataclasses.field(
        default_factory=dict)
    game_name: None | str = None
    """
    Maps LinkLink item id to a list of list of location IDs, representing
    which progressive LinkLink item count to unlock what locations.
    """
    accessibility: int = Accessibility.option_full

    @classmethod
    def from_slot_data(cls, slot_data) -> "SlotData":
        """
        Parse slot data received from the AP server.
        """
        self = cls()

        if type(slot_data) is not dict:
            raise InvalidSlotDataException("Slot Data is not a dict")

        if "version" not in slot_data:
            raise InvalidSlotDataException("Missing version")
        version = slot_data["version"]
        if type(version) is not int:
            raise InvalidSlotDataVersionException(
                "Invalid version type, expected int "
                f"but got {type(slot_data["version"])}")
        elif version != 1:
            raise InvalidSlotDataVersionException(
                f"Invalid version {slot_data["version"]}, "
                "expected version 1")
        self.version = version

        if "linklink_game_name" not in slot_data:
            raise InvalidSlotDataException(
                "Missing linklink_game_name")
        game_name = slot_data["linklink_game_name"]
        if game_name is not None and type(game_name) is not str:
            raise InvalidSlotDataException(
                "Invalid linklink_game_name type, expected null or str "
                f"but got {type(game_name)}")
        self.game_name = game_name

        if "linklink_ids" not in slot_data:
            raise InvalidSlotDataException(
                "Missing linklink_ids")
        for str_item_id, locs in slot_data["linklink_ids"].items():
            if type(str_item_id) is not str:
                raise InvalidSlotDataException(
                    "linklink_ids: item id is not a str")
            try:
                if not (100 <= int(str_item_id, base=10)):
                    raise InvalidSlotDataException(
                        "linklink_ids: item id out of bounds")
            except ValueError:
                raise InvalidSlotDataException(
                    "linklink_ids: item id is not a decimal number")
            if type(locs) is not list:
                raise InvalidSlotDataException(
                    f"linklink_ids[{str_item_id}] invalid type, "
                    f"expected list but got {type(locs)}")
            for i, sub_locs in enumerate(locs):
                if type(sub_locs) is not list:
                    raise InvalidSlotDataException(
                        f"linklink_ids[{str_item_id}][{i}] invalid type, "
                        f"expected list but got {type(sub_locs)}")
                for j, loc_id in enumerate(sub_locs):
                    if type(loc_id) is not int:
                        raise InvalidSlotDataException(
                            f"linklink_ids[{str_item_id}][{i}][{j}] "
                            "invalid type, "
                            f"expected int but got {type(loc_id)}")
                    elif not (1 <= loc_id):
                        raise InvalidSlotDataException(
                            f"linklink_ids[{str_item_id}][{i}][{j}] "
                            f"invalid value {loc_id}")
        self.linklink_ids = {
            int(item_id, base=10): locs
            for item_id, locs in slot_data["linklink_ids"].items()
        }

        if "accessibility" not in slot_data:
            raise InvalidSlotDataException(
                "Missing accessibility")
        accessibility = slot_data["accessibility"]
        if type(accessibility) is not int:
            raise InvalidSlotDataException(
                "Invalid accessibility type, expected int "
                f"but got {type(accessibility)}")
        elif accessibility not in SUPPORTED_ACCESSIBILITY:
            raise InvalidSlotDataException(
                f"Unknown accessibility setting {accessibility}")
        self.accessibility = accessibility

        return self

    def get_locations_to_unlock(self, items: collections.abc.Iterable[int]
                                ) -> set[int]:
        return self.get_locations_to_unlock_by_count(
            collections.Counter(items))

    def get_locations_to_unlock_by_count(self,
                                         counts: collections.abc.Mapping[int,
                                                                         int]
                                         ) -> set[int]:
        locs: set[int] = set()
        for received_item_id, count in counts.items():
            if received_item_id not in self.linklink_ids:
                continue
            linklink_locations = self.linklink_ids[received_item_id]
            for i in range(min(count, len(linklink_locations))):
                locs |= set(linklink_locations[i])
        return locs

    def get_all_locations(self) -> set[int]:
        return set(
            loc_id
            for item_id, locs_list in self.linklink_ids.items()
            for loc_ids in locs_list
            for loc_id in loc_ids
        )

    def to_slot_data(self) -> dict:
        """
        Output a dict for use in slot data.
        """
        assert self.accessibility in SUPPORTED_ACCESSIBILITY
        return {
            "accessibility": self.accessibility,
            "linklink_ids": {
                # JSON doesn't support ints as keys, so we do it ourselves
                str(item_id): item_locs
                for item_id, item_locs in self.linklink_ids.items()
            },
            "linklink_game_name": self.game_name,
            "version": self.version,
        }
