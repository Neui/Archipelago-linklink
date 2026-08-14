Archipelago LinkLink
====================

LinkLink is an custom Archipelago meta-world that allows players to combine
items into one item.
For example, all Swords from different Zelda games are unlocked by
finding a singular "Sword" for LinkLink.

This is conceptionally similar to the built-in [`item_link`][ap-item-link],
except it works across different games.
This is inspired by the [Manual][ap-manual]-based
[linklink by silasary][linklink-silasary]
and [linklink fork by nicopop][linklink-nicopop], but this implementation
is independent of them.

[ap-item-link]: https://archipelago.gg/tutorial/Archipelago/advanced_settings_en#:~:text=item%5Flinks,-For
[ap-manual]: https://github.com/ManualForArchipelago/Manual/tree/main
[linklink-silasary]: https://github.com/silasary/linklink
[linklink-nicopop]: https://github.com/nicopop/linklink

Please view [the documentation](./linklink/docs) for more information, including setup
and usage.

Features
--------

- Link different items (from different games) together into one item.
    - You can select which players this is being done to.
- Automatic Client: Locations are automatically sent upon receiving them.
    - Goaling is automatic as well when using `accessibility: full`,
      but manual goaling is available when using `accessibility: minimal`.
- Specialised mode: Put the player YAML as `LinkLink.yaml` into the apworld
  to disable dynamic datapackages.
  - This mode works with Universal Tracker.

AI Usage Disclosure
-------------------

No generative AI, no LLM and no other machine learning models were used in
the creation of this project (code, documentation and images).
