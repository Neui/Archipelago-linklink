import asyncio
import collections
import logging
import sys
import typing

from . import specialised
from . import game_name

from CommonClient import ClientCommandProcessor, CommonContext, logger, \
    server_loop, gui_enabled, get_base_parser, handle_url_arg, ClientStatus
import Utils


if __name__ == "__main__":
    Utils.init_logging("LinkLinkClient", exception_logger="Client")


if typing.TYPE_CHECKING:
    import kvui


class LinkLinkCommandProcessor(ClientCommandProcessor):
    ctx: "LinkLinkContext"

    def _cmd_pause(self):
        """Pause the automatic sending and goaling until /unpause"""
        logger.info("Now pausing the automatic sending of items and goal.")
        self.ctx.pause_send = True

    def _cmd_unpause(self):
        """Continue the automatic sending and goaling until /unpause"""
        logger.info("Now continuing the automatic sending of items and goal.")
        self.ctx.pause_send = False
        self.ctx._check_and_send_items_and_goal()

    def _cmd_goal(self, confirm=None):
        """Trigger goal (for minimal accessibility)."""
        goal_word = self.ctx.goal_word
        if self.ctx.accessibility is None:
            logger.info("/goal is only works if connected to a slot with "
                        "accessibility: minimal.")
            return

        if self.ctx.accessibility != 2:  # Minimal accessibility
            if confirm == "Neui":
                logger.info("No, you don't get special access by doing that.")
            logger.info("/goal is only available if it was generated with "
                        "accessibility: minimal. To trigger goal, send "
                        "all items, or run !release in the client, "
                        "or on the server console run /release.")
            return

        if confirm is None:
            # TODO: Check server release/collect status for better message
            logger.info("Warning: Triggering goal may trigger "
                        "release and/or collect, depending on the "
                        "server settings.")
            logger.info("/goal exists for minimal accessibility "
                        "so that every slot can be goaled.")
            logger.info(f"To goal, run /goal \"{goal_word}\"")
        elif confirm == goal_word:
            if not self.ctx.server \
                    or not self.ctx.server.socket.open \
                    or self.ctx.server.socket.closed:
                logger.info("You need to be connected to a server first "
                            "before you can trigger /goal.")
            else:
                logger.info("Manually triggering goaling.")
                Utils.async_start(
                    self.ctx._trigger_goal(),
                    name="LinkLink manual /goal"
                )
        elif confirm == "moo":
            logger.info("There are no Easter Eggs in this program.")
        else:
            if confirm == "mooo":
                logger.debug(
                    "There really are no Easter Eggs in this program.")
            logger.info("Wrong /goal word, please check /goal message.")


class LinkLinkContext(CommonContext):

    tags = {"LinkLinK"} | CommonContext.tags
    if specialised.is_specialised:
        game = game_name
    else:
        game = ""  # Because of specialised mode
        tags |= {"TextOnly"}  # Workaround for server to accept us
    # TODO: Better document 0b111
    items_handling = 0b111  # receive all items for /received
    want_slot_data = True
    command_processor = LinkLinkCommandProcessor

    use_server_password = False
    connected = False
    has_hinted = []

    pause_send = False
    goal_word = "SURE"  # TODO: Make this random?

    def __init__(self, server_address=None, password=None):
        super().__init__(server_address, password)
        self.linklink_ids: dict[int, list[list[int]]] = {}
        self.accessibility: int | None = None

    def linklink_get_locations_to_unlock(self) -> set[int]:
        counts = collections.Counter(ni.item for ni in self.items_received)
        logging.debug("Received item counts: " + str(counts))
        locs: set[int] = set()
        for received_item_id, count in counts.items():
            if received_item_id not in self.linklink_ids:
                continue
            linklink_locations = self.linklink_ids[received_item_id]
            for i in range(min(count, len(linklink_locations))):
                locs |= set(linklink_locations[i])
        logging.debug("Unlocked locations to send: " + str(locs))
        return locs

    def linklink_get_all_possible_locations(self) -> set[int]:
        return set(
            loc_id
            for item_id, locs_list in self.linklink_ids.items()
            for loc_ids in locs_list
            for loc_id in loc_ids
        )

    async def _trigger_goal(self) -> None:
        await self.send_msgs([{"cmd": "StatusUpdate",
                               "status": ClientStatus.CLIENT_GOAL}])

    def _check_and_send_items_and_goal(self) -> None:
        locs: None | set[int] = None
        try:
            locs = self.linklink_get_locations_to_unlock()
        except Exception as e:
            import traceback
            import sys
            traceback.print_exception(e, file=sys.stdout)
            raise
        all_locations = self.linklink_get_all_possible_locations()
        if locs:
            Utils.async_start(
                self.check_locations(locs),
                name="LinkLink send items"
            )
            if locs == all_locations:
                Utils.async_start(
                    self._trigger_goal(),
                    name="LinkLink trigger goal"
                )
        if self.game \
                and self.checked_locations == all_locations:
            Utils.async_start(
                self._trigger_goal(),
                name="LinkLink trigger goal from release"
            )

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect(game="")

    def on_package(self, cmd: str, args: dict):
        if cmd == "Connected":
            self.game = self.slot_info[self.slot].game
            if not self.game.startswith("LinkLink"):
                logger.info("Doesn't look like a LinkLink game.")
                Utils.async_start(
                    self.disconnect(False),
                    name="LinkLink disconnect (invalid game)"
                )
                self.gui_error("Only LinkLink is supported",
                               "The connected slot does not look like a "
                               "LinkLink game. Please connect to a LinkLink "
                               "slot.")
                return
            slot_data = args.get("slot_data")
            logger.debug("slot_data: " + repr(slot_data))
            if type(slot_data) is not dict:
                raise Exception("Invalid slot_data, "
                                "is this the correct game/slot? "
                                "(not a dict)")
            elif "version" not in slot_data:
                raise Exception("Invalid slot_data, "
                                "is this the correct game/slot? "
                                "(missing version)")
            elif slot_data["version"] != 1:
                raise Exception(
                    f"Invalid slot_data version {slot_data["version"]}, "
                    "is this the correct game/slot/apworld? "
                    "Expected version 1")
            elif "linklink_ids" not in slot_data:
                raise Exception("Invalid slot_data, "
                                "is this the correct game/slot? "
                                "(missing linklink_ids)")
            else:
                # TODO: verify data
                self.linklink_ids = {
                    int(item_id): locs
                    for item_id, locs in slot_data["linklink_ids"].items()
                }
                logger.debug("linklink_ids: " + repr(self.linklink_ids))
            self.accessibility = slot_data.get("accessibility", None)

            if self.pause_send:
                logger.info("Automatic sending of items and goal is PAUSED. "
                            "Use /unpause (and /pause) to change this.")
            else:
                logger.info("Automatic sending of items and goal is ON. "
                            "Use /pause (and /unpause) to change this.")
            if not specialised.is_specialised:
                Utils.async_start(
                    self.update_tags(self.tags - {"TextOnly"}),
                    name="LinkLink fix tags"
                )

        if cmd == "ReceivedItems" or cmd == "RoomUpdate":
            # RoomUpdate includes checked locations when it got released
            if not self.pause_send:
                self._check_and_send_items_and_goal()

    async def update_tags(self, new_tags: set[str]):
        if self.tags != new_tags \
                and self.server \
                and not self.server.socket.closed:
            self.tags = new_tags
            await self.send_msgs([{"cmd": "ConnectUpdate", "tags": self.tags}])

    async def disconnect(self, allow_autoreconnect: bool = False):
        await super().disconnect(allow_autoreconnect)
        if specialised.is_specialised:
            self.game = ""
        self.tags = LinkLinkContext.tags
        self.linklink_ids = {}
        self.accessibility = None

    def make_gui(self) -> "type[kvui.GameManager]":
        ui = super().make_gui()
        ui.base_title = f"{game_name} Client"
        return ui


async def main(args):
    ctx = LinkLinkContext(args.connect, args.password)
    ctx.auth = args.name
    ctx.server_task = asyncio.create_task(server_loop(ctx),
                                          name="server loop")

    if gui_enabled:
        ctx.run_gui()
    ctx.run_cli()  # TODO: Wouldn't this re-run as cli?

    await ctx.exit_event.wait()
    await ctx.shutdown()


def launch(*args):
    import colorama

    parser = get_base_parser(
        description=f"{game_name} Archipelago Client, for text interfacing.")
    parser.add_argument('--name', default=None, help="Slot Name to connect as")
    parser.add_argument("url", nargs="?", help="Archipelago connection url")
    args = parser.parse_args(args)
    args = handle_url_arg(args, parser=parser)

    # use colorama to display colored text highlighting on windows
    colorama.init()
    # TODO: Current TextClient uses colorama.just_fix_windows_console

    asyncio.run(main(args))
    colorama.deinit()


if __name__ == '__main__':
    logging.getLogger().setLevel(logging.INFO)
    launch(*sys.argv[1:])
