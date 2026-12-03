import asyncio
import collections
import logging
import sys
import typing

from . import specialised
from . import game_name
from . import slotdata
from . import LinkLink as LinkLinkWorld

from CommonClient import ClientCommandProcessor, CommonContext, logger, \
    server_loop, gui_enabled, get_base_parser, handle_url_arg, ClientStatus
import Utils
from Options import Accessibility


if __name__ == "__main__":
    Utils.init_logging("LinkLinkClient", exception_logger="Client")


if typing.TYPE_CHECKING:
    import kvui


class LinkLinkCommandProcessor(ClientCommandProcessor):
    ctx: "LinkLinkContext"

    def _cmd_pause(self):
        """Pause the automatic sending and goaling until /unpause"""
        self.ctx.set_pause_send(True)

    def _cmd_unpause(self):
        """Continue the automatic sending and goaling until /unpause"""
        self.ctx.set_pause_send(False)

    def _cmd_goal(self, confirm=None):
        """Trigger goal (for minimal accessibility)."""
        goal_word = self.ctx.goal_word
        if self.ctx.linklink_slot_data is None:
            logger.info("/goal is only works if connected to a slot with "
                        "accessibility: minimal.")
            return

        if self.ctx.is_goaled:
            logger.info("This slot is already goaled. You can not goal again.")
            return

        accessibility = self.ctx.linklink_slot_data.accessibility
        if accessibility != Accessibility.option_minimal:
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
    is_goaled = False

    def __init__(self, server_address=None, password=None):
        super().__init__(server_address, password)
        self.linklink_slot_data: None | slotdata.SlotData = None
        self.is_goaled = False

    @property
    def is_paused(self) -> bool:
        return self.pause_send

    def set_pause_send(self, paused: bool, loud=True, check=True):
        self.pause_send = paused

        if self.ui is not None:
            self.ui.change_pause_button(paused)

        if loud:
            if paused:
                logger.info(
                    "Now pausing the automatic sending of items and goal.")
            else:
                logger.info(
                    "Now continuing the automatic sending of items and goal.")

        if not paused and check:
            self._check_and_send_items_and_goal()

    def toggle_pause_send(self, loud=True, check=True):
        self.set_pause_send(not self.pause_send, loud=loud, check=check)

    def linklink_get_locations_to_unlock(self) -> set[int]:
        if self.linklink_slot_data is None:
            return set()
        return self.linklink_slot_data.get_locations_to_unlock(
            ni.item for ni in self.items_received
        )

    def linklink_get_all_possible_locations(self) -> set[int]:
        if self.linklink_slot_data is None:
            return set()
        return self.linklink_slot_data.get_all_locations()

    async def _trigger_goal(self) -> None:
        await self.send_msgs([{"cmd": "StatusUpdate",
                               "status": ClientStatus.CLIENT_GOAL}])

    def _check_and_send_items_and_goal(self) -> None:
        if self.linklink_slot_data is None:
            return  # Do nothing if we have no data

        try:
            locs = self.linklink_get_locations_to_unlock()
        except Exception as e:
            import sys
            import traceback
            # Default handler doesn't print the traceback by default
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

        if self.linklink_slot_data is not None and \
                self.checked_locations == all_locations:
            Utils.async_start(
                self._trigger_goal(),
                name="LinkLink trigger goal from release"
            )

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect(game=self.game)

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
            logger.debug("slot_data: %r", slot_data)
            try:
                sd = slotdata.SlotData.from_slot_data(slot_data)
            except slotdata.InvalidSlotDataException as e:
                # TODO: Check using gui_error?
                raise Exception("Invalid slot data, "
                                "is this the correct game/slot? "
                                f"({e})")
            except slotdata.InvalidSlotDataVersionException as e:
                raise Exception("Invalid slot data, "
                                "is this the correct game/slot/APWorld? "
                                f"({e})")
            logger.debug("linklink: %r", sd)
            self.linklink_slot_data = sd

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
            self.set_notify(self._datastorage_name_client_status)

        if cmd == "ReceivedItems" or cmd == "RoomUpdate":
            # RoomUpdate includes checked locations when it got released
            if not self.is_paused:
                self._check_and_send_items_and_goal()
        elif (cmd == "Retrieved" or cmd == "SetReply") and \
                self.stored_data.get(self._datastorage_name_client_status,
                                     None) == ClientStatus.CLIENT_GOAL:
            logger.debug("Server told us we are goaled")
            self.is_goaled = True

    @property
    def _datastorage_name_client_status(self) -> str:
        return f"_read_client_status_{self.team}_{self.slot}"

    def event_invalid_game(self):
        if self.game and not specialised.is_specialised:
            logger.info("It looks like the room port may have changed. "
                        "Double check and manually connect again.")
        return super().event_invalid_game()

    async def update_tags(self, new_tags: set[str]):
        if self.tags != new_tags \
                and self.server \
                and not self.server.socket.closed:
            self.tags = new_tags
            await self.send_msgs([{"cmd": "ConnectUpdate", "tags": self.tags}])

    async def disconnect(self, allow_autoreconnect: bool = False):
        await super().disconnect(allow_autoreconnect)
        if not specialised.is_specialised and not allow_autoreconnect:
            self.game = LinkLinkContext.game
            self.tags = set(LinkLinkContext.tags)
        self.linklink_slot_data = None
        self.is_goaled = False

    def make_gui(self) -> "type[kvui.GameManager]":
        from kvui import GameManager
        from kivy.metrics import dp
        from kivymd.uix.button import MDButton, MDButtonText

        class LinkLinkGameManager(GameManager):
            base_title = f"{game_name} Client " \
                f"{LinkLinkWorld.world_version.as_simple_string()} " \
                "| Archipelago"

            def build(self):
                b = super().build()

                self.pause_button_text = MDButtonText(text="/pause")
                button = MDButton(self.pause_button_text,
                                  style="filled", size=(dp(100), dp(70)),
                                  radius=5, size_hint_x=None, size_hint_y=None,
                                  pos_hint={"center_y": 0.55},
                                  on_press=self._press_pause_button)
                self.pause_button = button
                button.height = self.server_connect_bar.height
                self.connect_layout.add_widget(button)
                self.change_pause_button(self.ctx.pause_send)

                return b

            def _press_pause_button(self, _):
                self.ctx.toggle_pause_send()

            def change_pause_button(self, paused: bool):
                if paused:
                    self.pause_button_text.text = "/unpause"
                else:
                    self.pause_button_text.text = "/pause"

        return LinkLinkGameManager


async def main(args):
    ctx = LinkLinkContext(args.connect, args.password)
    ctx.auth = args.name
    ctx.server_task = asyncio.create_task(server_loop(ctx),
                                          name="server loop")
    ctx.pause_send = args.paused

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
    parser.add_argument('--paused', default=False, action='store_true',
                        help="Start as being paused")
    parser.add_argument("url", nargs="?", help="Archipelago connection url")
    args = parser.parse_args(args)
    args = handle_url_arg(args, parser=parser)

    colorama.just_fix_windows_console()

    asyncio.run(main(args))
    colorama.deinit()


if __name__ == '__main__':
    logging.getLogger().setLevel(logging.INFO)
    launch(*sys.argv[1:])
