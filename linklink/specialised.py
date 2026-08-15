import itertools
import pkgutil

import Utils

from .linklink import LinkLink

try:
    ll_file = pkgutil.get_data(__name__, "LinkLink.yaml")
    ll_yaml = Utils.parse_yaml(ll_file)
    linklink: LinkLink = LinkLink.from_data(
        ll_yaml["LinkLink"]["link_link_data"])
    locations: dict[str, list[list[int]]] = {}
    _id = 100
    for item_name in sorted(linklink.items):
        item_info = linklink.items[item_name]
        locations_per_item = item_info.locations_per_item \
                             if item_info.locations_per_item is not None \
                             else linklink.locations_per_item
        locations[item_name] = list(
            map(list, itertools.batched(
                    range(_id, _id + locations_per_item * item_info.count),
                locations_per_item
            ))
        )
        _id += locations_per_item * item_info.count
    del _id
    is_specialised = True
except (FileNotFoundError, OSError):
    linklink = LinkLink()
    locations: dict[str, list[list[int]]] = {}
    is_specialised = False
