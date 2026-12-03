from typing import Any
from dataclasses import dataclass

from Options import Choice, OptionGroup, PerGameCommonOptions, \
    OptionDict, OptionList, Visibility, Toggle

from . import specialised


class VictimsType(Choice):
    """
    If "only", then LinkLink will only apply to the specified slots.
    If "excluded", then LinkLink will apply to all slots exepect the specified slots.
    """

    display_name = "Victim Slots Type"
    option_only = 0
    option_excluded = 1
    default = 1


class Victims(OptionList):
    """
    A list of resolved slot names.
    The exact function depends on Victim Slots Type:
    - If set to "Only", then the slots listed here will have their items be
      put into LinkLink.
    - If set to "Excluded", then all other slots than the ones listed here
      will have their items be put into LinkLink.
    Note that the slot names listed here are already resloved,
    meaning "{NUMBER}" and slot name truncation should already be applied.
    """

    display_name = "Victim Slots"


class SpectatorSlot(Toggle):
    """
    Mark this slot as a spectator.
    This means this slot won't show up in some trackers, and will be considered
    goaled by default. This also means commands like `!release` and `!collect`
    will be available if enabled by the server.
    You still need the LinkLink Client running to send the items.
    """

    display_name = "Spectator Slot"


class LinkLinkData(OptionDict):
    """
    Specifies which items are linked together.
    """

    display_name = "LinkLink Data"
    # Gets very big in the spoiler log, so disable showing this in there
    visibility = Visibility.all & ~Visibility.spoiler


@dataclass
class LinkLinkOptions(PerGameCommonOptions):
    victims_type: VictimsType
    victims: Victims

    spectator_slot: SpectatorSlot

    if not specialised.is_specialised:  # TODO: Remove this to implement overwriting
        link_link_data: LinkLinkData


option_groups = [
    OptionGroup(
        "Victim Slots",
        [VictimsType, Victims],
    ),
]

option_presets: dict[str, dict[str, Any]] = {}
