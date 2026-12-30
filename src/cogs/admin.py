from discord import Interaction, app_commands
from discord.ext import commands

from src.config import config
from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import DATE_FORMAT, get_next_date, now, time_error
from src.views import (
    CompConfirm,
    CompDetails,
    MessageConfirm,
    PuzzlePagesView,
    RescheduleConfirm,
    RescheduleModal,
    TextConfirm,
)

EXEC_ROLE = config["EXEC_ROLE"]


@app_commands.default_permissions(manage_guild=True)
@app_commands.guild_only()
class Admin(commands.GroupCog):
    """Exec-only commands for running comp and managing puzzles."""

    def __init__(self, bot):
        self.bot = bot
        self.comp = bot.comp
        self.puzzles = PuzzleRepo(bot.db)

    @commands.GroupCog.listener()
    async def on_ready(self):
        print("Admin ready!")

    # ---------- start comp ----------
    @app_commands.command(name="start_comp", description="Start a competition")
    @app_commands.describe(
        name="Just put the term the competition is running in (e.g. T3)",
        start_date="Date of the first puzzle release. Must be a Monday. Format: DD/MM (e.g. 25/12)",
    )
    @commands.has_role(EXEC_ROLE)
    async def start_comp(
        self,
        interaction: Interaction,
        name: app_commands.Range[str, 1, 64],
        start_date: app_commands.Range[str, 3, 5],
    ):
        if self.comp.is_setup:
            await interaction.response.send_message(
                "Only 1 comp can run at a time! End the current comp to start a new one",
                ephemeral=True,
            )
            return

        start = get_next_date(start_date)
        if start is None:
            await interaction.response.send_message(
                "Invalid start date!", ephemeral=True
            )
            return
        if start.weekday() != 0:
            await interaction.response.send_message(
                f"{start.strftime(DATE_FORMAT)} is a {start.strftime('%A')}, "
                "but start date must be a monday!",
                ephemeral=True,
            )
            return

        if not await CompConfirm(interaction, self.comp, name, start).prompt():
            return

        # Check another admin didn't start a different comp while confirm was open
        if not self.comp.start(name, start):
            await interaction.followup.send(content="A different comp has just begun!")
            return

        await interaction.followup.send(
            f"## ✅ {name} WOPC is setup!\n"
            f"**Status: {self.comp.status_text}\n"
            "Make sure to add puzzles!**"
        )

    # ---------- end comp ----------
    @app_commands.command(name="end_comp", description="End a competition")
    @commands.has_role(EXEC_ROLE)
    async def end_comp(self, interaction: Interaction):
        if not self.comp.is_setup:
            await interaction.response.send_message("No comp to end!", ephemeral=True)
            return
        confirm_text = f"Are you sure?\n**Status: {self.comp.status_text}**"
        if not await TextConfirm(interaction, confirm_text).prompt():
            return
        self.comp.end()
        await interaction.followup.send("Comp ended.")

    # ---------- comp details ----------
    @app_commands.command(
        name="comp_details", description="Get admin competition details"
    )
    @commands.has_role(EXEC_ROLE)
    async def comp_details(self, interaction: Interaction):
        if not self.comp.is_setup:
            await interaction.response.send_message(
                "No comp running right now!", ephemeral=True
            )
            return
        await interaction.response.send_message(view=CompDetails(self.comp))

    # ---------- add puzzle ----------
    @app_commands.command(
        name="add_puzzle",
        description="Schedule a puzzle to be released during the comp",
    )
    @app_commands.describe(
        week="The week this puzzle is scheduled for",
        type="The type of the puzzle",
        image="URL to the image of the puzzle",
        answer="The answer to the puzzle",
        writer="Writer of the puzzle",
        link="Optional link to an interactive version",
    )
    @commands.has_role(EXEC_ROLE)
    async def add_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
        image: str,
        answer: str,
        writer: str,
        link: str | None = None,
    ):
        """Adds a puzzle in its scheduled slot (week + type).

        If the slot's release time has passed, ask for confirmation and gives an
        option to reschedule. If not rescheduled, puzzle releases immediately.
        """
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        release_time = self.comp.release_datetime(week, type)
        if release_time is None:
            await interaction.response.send_message(
                "Unknown puzzle type!", ephemeral=True
            )
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is not None:
            await interaction.followup.send(
                f"Puzzle for Week {week} {type} already exists!"
            )
            return

        if release_time <= now():
            confirm = RescheduleConfirm(
                interaction, "⚠️ The release time has passed!", "Proceed?", now()
            )
            if not await confirm.prompt():
                return
            release_time = max(confirm.value, now())

        if not await self.puzzles.add_puzzle(
            puzzle_id, image, answer, writer, link, release_time
        ):
            await interaction.followup.send(f"Week {week} {type} already exists!")
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}\n"
            f"Puzzle will release on <t:{int(release_time.timestamp())}:F>"
        )

    # ---------- delete puzzle ----------
    @app_commands.command(
        name="delete_puzzle", description="Delete a scheduled puzzle from comp"
    )
    @app_commands.describe(
        week="The week the puzzle is scheduled for", type="The type of the puzzle"
    )
    @commands.has_role(EXEC_ROLE)
    async def delete_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.followup.send(f"No puzzle exists for {puzzle_id}!")
            return
        if puzzle.released:
            await interaction.followup.send("Cannot delete a released puzzle!")
            return

        await self.puzzles.delete_puzzle(puzzle_id)
        await interaction.followup.send(f"Puzzle {puzzle_id} deleted!\n")

    # ---------- list puzzle ----------
    @app_commands.command(
        name="list_puzzles", description="Lists all puzzles in running competition"
    )
    @commands.has_role(EXEC_ROLE)
    async def list_puzzles(self, interaction: Interaction):
        await interaction.response.defer()

        puzzles = await self.puzzles.get_puzzles()
        if not puzzles:
            await interaction.followup.send("No puzzles available!")
            return

        await interaction.followup.send(
            view=PuzzlePagesView(
                interaction, puzzles, self.comp.weeks, self.comp.week()
            )
        )

    # ---------- reschedule puzzle ----------
    @app_commands.command(
        name="reschedule_puzzle",
        description="Reschedule the release day/time of a puzzle",
    )
    @app_commands.describe(
        week="The week of the puzzle needing rescheduling",
        type="The type of the puzzle needing rescheduling",
    )
    @commands.has_role(EXEC_ROLE)
    async def reschedule_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        """Reschedules the release of unreleased puzzle by sending a modal.

        Modal must be the first response, so the puzzle is checked and can't be
        deferred until after the modal. After the modal replies use modal.interaction.
        After confirming the new release time, offer to notify competitors.
        """
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.response.send_message(
                f"No puzzle exists for {puzzle_id}!"
            )
            return
        if puzzle.released:
            await interaction.response.send_message(
                "Cannot reschedule a released puzzle!"
            )
            return

        modal = RescheduleModal(puzzle.release_time)
        await interaction.response.send_modal(modal)  # Send modal as first response
        await modal.wait()
        if modal.value is None:
            return

        new_dt = modal.value
        if error := time_error(new_dt, puzzle.release_time):
            await modal.interaction.response.send_message(error, ephemeral=True)
            return

        await modal.interaction.response.defer()
        await self.puzzles.update_release(puzzle_id, new_dt)
        ts = int(new_dt.timestamp())
        await modal.interaction.followup.send(
            f"Release time for {puzzle_id} changed to <t:{ts}:F>!"
        )

        default_msg = f"Week {week}'s {type} will now release at <t:{ts}:F>!"
        await self._announce_reschedule(modal.interaction, default_msg)

    async def _announce_reschedule(self, mi: Interaction, default: str):
        """Offers to post a notice of reschedule to the release channel."""
        notice = MessageConfirm(mi, "Notify competitors?", default)
        if not await notice.prompt():
            return

        channel = self.bot.get_channel(int(self.comp.channel_id))
        if channel is None:
            await mi.followup.send(content="Couldn't find announcement channel!")
            return
        await channel.send(notice.text)
        await mi.followup.send(content="Notice of reschedule sent!")

    # ---------- autocomplete ----------
    async def type_autocomplete(
        self, _i: Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=t, value=t)
            for t in self.comp.puzzle_types
            if current.lower() in t.lower()
        ][:25]

    add_puzzle.autocomplete("type")(type_autocomplete)
    delete_puzzle.autocomplete("type")(type_autocomplete)
    reschedule_puzzle.autocomplete("type")(type_autocomplete)


async def setup(bot):
    await bot.add_cog(Admin(bot))
