LinkLink
========

Where is the options page?
--------------------------

The [player options page for this game](../player-options) contains all the
options you need to configure and export a config file.

What is LinkLink?
-----------------

LinkLink is an custom Archipelago meta-world that allows players to combine
items into one item.
For example, all Swords from different Zelda games are unlocked by
finding a singular "Sword" for LinkLink.

This is conceptionally similar to the built-in `item_link`,
except it works across different games.

If you have the .apworld installed into your
[Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases/latest)
installation, you can "play" LinkLink.

Why does LinkLink exist?
------------------------

Archipelago provides a `link_items` mechanism to link items together.
However, the big limitation is that it doesn't work across different games.
Because of this, LinkLink fills the gap of this limitation.

Once I'm inside the LinkLink Client, how do I actually "play" LinkLink?
-----------------------------------------------------------------------

If you are connected to a LinkLink slot, there is nothing more you need to do.
When you'll receive an item, the LinkLink Client will automatically
unlock the locked locations from that item.

Additionally, LinkLink Client will goal automatically when all locations are
unlocked, but a manual usage of the `/goal` Client command may be required
when playing with minimal accessibility.
