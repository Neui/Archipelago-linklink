LinkLink Setup Guide
====================

Required Software
-----------------

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases/latest)
- [LinkLink apworld](https://github.com/Neui/Archipelago-LinkLink/releases)

How to play
-----------

First, you need a room to connect to.
For this, you or someone you know has to generate a game.
This will not be explained here, instead check the
[Archipelago Setup Guide](/tutorial/Archipelago/setup_en#generating-a-game).

You also need to have [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases/latest) installed
and the [LinkLink apworld](https://github.com/Neui/Archipelago-LinkLink/releases) installed into Archipelago.

From here, connecting to your LinkLink slot is easy. There are two scenarios.

### Webhost Room

If your room is hosted on a WebHost (e.g. [archipelago.gg](https://archipelago.gg)),
you should be able to simply click on your name in the player list.
This will open the Archipelago Launcher and ask you whether you want to connect
with the Text Client or the LinkLink Client.
Choose "LinkLink Client", which should open it and connect automatically, and
unlocking locations automatically.

### Locally hosted room

If your room does not have a WebHost room page available,
you can launch the LinkLink Client manually.

Open the Archipelago Launcher, find "LinkLink Client" and click on "open" next
to it.
After a short while, the LinkLink Client should open.
Enter the server address at the top and click "Connect".
Then, enter your name.
If a password exists, enter the password.
You should now be connected and automatically unlocking locations.

Switching Rooms
---------------

The LinkLink Client can seamlessly switch rooms without restarting.
Simply click the "Disconnect" button, then connect to a different slot/room.
The pausing state (controlled via `/pause` and `/unpause`) will be kept between
connections, but not between sessions.

Goaling
-------

The LinkLink Client will goal automatically when all locations have been
unlocked.

However, when playing with minimal accessibility, there is a possibility that
not all locations can be unlocked.
This is intentional and this is what the accessibility settings does.
For this purpose, there is a `/goal` command you can use inside the
LinkLink Client.
`/goal` (without any arguments) will always tell how to goal the slot.

Do note that goaling prematurely may release and collect its items by the
server-configured goaling behaviour.
The LinkLink Client will never automatically issue `!release` or `!collect`
commands.

When the Spectator Slot option has been enabled (`spectator_slot: true`),
LinkLink will be created as a spectator slot instead as a player slot.
The Archipelago Server will automatically mark that slot as goaled without
triggering automatic release and collect, but `!release` and `!collect` may
still be run manually if those commands haven't been completely disabled
(`release_mode: disabled` and `collect_mode: disabled` in the `host.yaml`
or the equivalent `/option` server commands).

Pausing
-------

In the LinkLink Client, you can pause the automatic unlocking of locations
and goaling using the `/pause` and `/unpause` client commands.

The pausing state will persist between connections, but will be forgotten
when you close the client.

For example, you can run `/pause` before connecting, and then manually run
`/unpause` after the countdown to prevent LinkLink from sending any items
if someone already sent some items before the countdown.

There is currently no feature to automatically `/unpause` when a countdown ends.

Configuration
-------------

The LinkLink data is more complex what the Web Player Options page and
the Options Creator can handle.
Because of this, it is recommended to edit the player options file via an
plain text editor.

### Victims

Victims are players that LinkLink will take their items from.
They must correspond to the player names that are in the seed.
Player names that don't exist are silently ignored.

The `victims` option will a list of resolved player names.
Resolved player names are player names after any triggers were run and
special commands like `{number}` are replaced with their value.

What the `victims` option does depends on the `victims_type`:
- If `victims_type: only`, then only the players listed in `victims` will
  be affected.
- If `victims_type: excluded`, then all players that *aren't* listed in
  `victims` will be affected.

The LinkLink slot itself will always be excluded automatically.

### LinkLink Data

The `link_link_data` describes what kind of items exists and what
items of victims they contain, as well as some other configuration.

Here is an example to start with:
```yaml
LinkLink:
  # ... other options here ...
  link_link_data:
    # Specifies which items are linked together.
    version: 1 # Data schema version, must always be 1
    game_name: "Zelda" # Game name for specialised mode, ignored otherwise
    items: # Items LinkLink should create and how they work
      "Sword": # LinkLink creates an item called "Sword"
        count: 4 # There are max 4 of them
        groups: ["Swords"] # !hint Swords can hint a LinkLink Sword
        games: # For the following games, they'll take the following items:
          # For A Link to the Past, it'll take up to 4 Progressive Sword items
          # for each player playing that game, and put it behind requireing
          # 1/2/3/4 LinkLink Sword.
          "A Link to the Past": ["Progressive Sword"]
          # For Ocarina of Time, it'll take Kokiri Sword, Master Sword and
          # Giants Knife in a random order, which is independent of each
          # Ocarina of Time player.
          "Ocarina of Time": [["Kokiri Sword", "Master Sword", "Giants Knife"]]
          # For The Wind Waker, it works similar to A Link to the Past.
          "The Wind Waker": ["Progressive Sword"]
      "Big Sword":
        count: 1
        groups: ["Swords"] # !hint Swords may also hint this LinkLink Big Sword
        games:
          "A Link to the Past": ["Progressive Sword"]
          "Ocarina of Time": ["Biggoron Sword"]
          "The Wind Waker": ["Progressive Sword"]
```

The following sections detail how every option.
The value used is the default value if the option is not present.

#### `link_link_data` root

- `version: 1`: The version of the data schema.
  It must always be present and set to `1`.
- `game_name: "Unnamed"`: When in specialised mode (see section below),
  this is the "game name" of the APWorld that'll be referenced by the
  player options file and such.
  It'll be prepended with `LinkLink:`, so the game name in specialised mode
  will be `LinkLink: Zelda`.

  This option does nothing when not in specialised mode.
- `locations_per_item: 10`: When in specialised mode (see section below),
  this determines how many locations per item count will be reserved.
  If there are more than that amount of players, then the excess items
  will not be inserted into LinkLink and a warning will be generated during
  generation.

  This must be a integer number higher than 0.

  For example, `1x Sword` can only contain up to `10` players,
  and `2x Sword` can also contain up to `10` players.
  This option is overwritable per item.

  This option does nothing when not in specialised mode.
- `items: {}`: A map of item names used by LinkLink to Item Info, containing
  information on how the item works.

### Item Info

The key of the root `items` is the name of the Item that will be sent to
LinkLink, and the value is another object/dict containing the item information.

Note that the LinkLink Items are always progression because locations can only
be unlocked by progression items in Archipelago.

- `count: 100`: How many of said LinkLink item can appear in the world at
  maximum.
  This must be a integer number higher than or equal to 0.
  If 0, then it's the same as `disabled: true`.

  In specialised mode, it'll create
  `count` times `locations_per_item` locations.
- `locations_per_item: null`: When in specialised mode (see section below),
  this determines how many locations per item count will be reserved.
  If there are more than that amount of players, then the excess items
  will not be inserted into LinkLink and a warning will be generated during
  generation.

  This must be either be `null` (meaning use `locations_per_item` from the
  section above) or a integer number higher than 0.

  For example, `1x Sword` can only contain up to `10` players,
  and `2x Sword` can also contain up to `10` players.
  This option is overwritable per item.

  This option does nothing when not in specialised mode.
- `disable: false`: Set to `true` to disable this item.
  This is useful to quickly disable a LinkLink item.
  It'll still exists in the datapackage.
- `deprioritized false`: Add the deprioritized classification to this
  LinkLink item.
  This causes Archipelago to not place them on priority locations
  (marked via `priority_locations`) unless there are no other non-deprioritized
  progression items.
- `useful: false`: If `true`, add the useful classification to this
  LinkLink item.
  It does nothing, but some clients and games may mark the LinkLink item
  differently than just a progression item.
- `trap: false`: If `true`, add the trap classification to this LinkLink item.
  It does nothing, but some clients and games may mark the LinkLink item
  differently than just a progression item.
- `skip_balancing: false`: If `true`, add the skip balancing classification to
  this LinkLink item.
  This causes the LinkLink items to be ignored by progression balancing.
- `groups: []`: This item will be part of the specified item groups.
  Each element must be a string (text), and must not be an existing
  LinkLink item name.
  All LinkLink items will also be in the `LinkLink` group.
  This is useful for hinting purposes and can be used with the `!hint` command.
- `priority: 0`: LinkLink processes LinkLink Items sorted alphabetically
  (case-sensitive) within the same priority (highest first).
  This allows you to put excess game items into a lower priority LinkLink item.
  This must be an integer number, and can be negative and positive.
- `games: {}`: A list of games and their items that should be taken by this
  LinkLink item.

### Game Info & Items

The `games` member of an LinkLink item is a object/dict of game names (as key)
and a list of items to take from that game as the value.

The items to take are processed in the order of they appear in.

If it is a string (text), then that item will be taken repeatedly
until either `count` (from the LinkLink item) is reached or there is no more
game item to take.

Each taken item for a player is gated behind requiring an increasing amount of
said LinkLink item.
There is currently no way to have an LinkLink item unlock multiple items for
one player.

In the following example, the LinkLink item "Sword" will unlock "Kokiri Sword"
on the first "Sword" and "Master Sword" on the second "Sword":
```yaml
LinkLink:
  link_link_data:
    version: 1
    items:
      "Sword":
        count: 2
        games:
          # For each example, assume each sword in Ocarina of Time only appears
          # once in the seed and is not plando'd anywhere.
          # 1x Sword: Kokiri Sword; 2x Sword: Master Sword
          "Ocarina of Time": ["Kokiri Sword", "Master Sword"]
```

The string may either be a item name for said game, or an item group.
If it is an item group, it'll be replaced with the individual items in the item
group, sorted alphabetically.
This means that `"Ocarina of Time: ["Stones"]` is equivalent to
`"Ocarina of Time": ["Goron Ruby", "Kokiri Emerald", "Zora Sapphire"]`.
This transformation also applies to further usages of item names below.
Unknown item names will be ignored, and an warning will be outputted.

If an element is another list of strings (text), then a random item will be
chosen until there is no more items.

In the following example, the LinkLink item "Sword" will either unlock
"Kokiri Sword" or "Master Sword" first, then the other sword, and finally
"Biggoron Sword":
```yaml
LinkLink:
  link_link_data:
    version: 1
    items:
      "Sword":
        count: 3
        games:
          # Possibilites:
          # 1x Sword: Kokiri Sword; 2x Sword: Master Sword; 3x Sword: Biggoron Sword
          # 1x Sword: Master Sword; 2x Sword: Kokiri Sword; 3x Sword: Biggoron Sword
          "Ocarina of Time": [["Kokiri Sword", "Master Sword"], "Biggoron Sword"]
```

If an element is an object/dict, it looks like this:
- `items: []`: List of item names and groups to take.
  If an item group have been specified, it'll be expanded alphabetically as long
  as the item doesn't exists in said list.
- `shuffle: false`: If `true`, the items list will be shuffled before
  taking each item.
  If `true`, this is equivalent to using the `[["Item"]]` syntax described above.
  If `false`, this is equivalent to using the `["Item"]` syntax described above.
- `take_max: null`: How many items to take from this section.
  `null` means the limit is the LinkLink item count limit described earlier.

In the following example, the LinkLink item "Sword" will either unlock
"Kokiri Sword" or "Master Sword" first, then "Biggoron Sword", with the
last sword not being taken by LinkLink:
```yaml
LinkLink:
  link_link_data:
    version: 1
    items:
      "Sword":
        count: 2
        games:
          # Possibilites:
          # 1x Sword: Kokiri Sword; 2x Sword: Biggoron Sword
          # 1x Sword: Master Sword; 2x Sword: Biggoron Sword
          "Ocarina of Time":
            - items: ["Kokiri Sword", "Master Sword"]
              shuffle: true
              take_max: 1
            - "Biggoron Sword"
```

Specialised mode
----------------

LinkLink by default uses a dynamic datapackage because it generates items
and locations on demand depending on the `link_link_data` option.
This may cause some problems with some settings or APWorlds because
dynamic datapackages is a hack.

The "fix" is to use specialised mode:
Place the player options file with the LinkLink data into the APWorld,
and it'll enter specialised mode, which creates a fixed datapackage.
As a bonus, Universal Tracker will work with specialised mode.

The generic LinkLink client will work with slots made in specialised mode,
no additional installation or configuration required.
However, there will be a specialised client as well
(called something like "LinkLink: Game Name Client"), which is identical to
the normal LinkLink Client, but only allows connecting to the slots made in
said specialised mode.

### Creating such specialised mode APWorld

1. Create a `LinkLink` player options file (YAML) and fill out the data.
   Make sure to set `game_name` (for example, `game_name: "Zelda"`).
2. Copy the `linklink.apworld` into something like `linklink_zelda.zip`.
   The `linklink_zelda` is the "base name" you'll be using in the following
   steps and can be changed to your liking, but must be consistent.
3. Extract the `linklink_zelda.zip`.
   There should be a folder called `linklink`.
4. Rename the folder `linklink` to `linklink_zelda`.
5. Open `linklink_zelda/archipelago.json` in notepad (or any other plain text
   editor) and change `"game": "LinkLink"` to `"game": "LinkLink: Zelda"`
   where `Zelda` is the `game_name`.
   Save.
6. Copy the LinkLink player options file into the `linklink_zelda` folder
   as `LinkLink.yaml`.
7. Make a zip of the `linklink_zelda` folder itself (not only the contents).
   If you preview the zip, it should only contain the folder `linklink_zelda`
   with all the files.
8. Rename the created zip file to `linklink_zelda.apworld`.
9. (Re-)Start the Archipelago Launcher and open "Generate Template Options".
   The Players Templates folder should open and contain `LinkLink Zelda.yaml`
   player options file.
   The exact template file name depends on the `game_name` you have chosen.
   Put that file into the `Players` folder, modify the YAML to edit
   the player name and victims.
   Generate a seed, start a server with said seed and play.
