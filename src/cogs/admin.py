from datetime import datetime

import discord
from discord import app_commands
from discord.ext.commands import Cog

from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import DATE_FORMAT, now, time_error
from src.views import (
    CompConfirm,
    CompDetails,
    MessageConfirm,
    PuzzlePagesView,
    RescheduleConfirm,
    RescheduleModal,
    TextConfirm,
)


class Admin(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = bot.settings
        self.puzzles = PuzzleRepo(bot.db)

    @Cog.listener()
    async def on_ready(self):
        print("Admin ready!")

    # ---------- start comp ----------
    @app_commands.command(name="start_comp", description="Start a competition")
    @app_commands.describe(
        name="Just put the term the competition is running in (e.g. T3)",
        start_date="Date of the first puzzle release. Must be a Monday. Format: DD/MM (e.g. 25/12)",
    )
    # @commands.has_role(EXEC_ID)
    async def start_comp(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, 64],
        start_date: app_commands.Range[str, 3, 5],
    ):
        if self.settings.is_setup:
            await interaction.response.send_message(
                "Only 1 comp can run at a time! End the current comp to start a new one",
                ephemeral=True,
            )
            return

        today = now().date()
        try:
            start = datetime.strptime(f"{start_date}/{today.year}", DATE_FORMAT).date()
            if start < today:
                start = start.replace(year=today.year + 1)
        except ValueError:
            await interaction.response.send_message(
                "Invalid start date!",
                ephemeral=True,
            )
            return
        if start.weekday() != 0:
            await interaction.response.send_message(
                f"You chose {start.strftime(DATE_FORMAT)} {start.strftime('%A')}, "
                "but start date MUST be a monday!",
                ephemeral=True,
            )
            return

        if not await CompConfirm(interaction, self.settings, name, start).prompt():
            return

        # Check that a different comp hadn't just begun
        if not self.settings.start(name, start):
            await interaction.followup.send(
                content="Not started since different comp has begun!"
            )
            return

        await interaction.followup.send(
            f"## ✅ {name} WOPC is setup!\n"
            f"**Status: {self.settings.status_text}\n"
            "Make sure to add puzzles!**"
        )
        # TODO Setup tasks loop

    # ---------- end comp ----------
    @app_commands.command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(self, interaction: discord.Interaction):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        if not await TextConfirm(
            interaction,
            "Are you sure you want to end comp?\n"
            f"**Status: {self.settings.status_text}**\n",
        ).prompt():
            return
        self.settings.end()
        await interaction.followup.send("Comp ended.")

    # ---------- comp details ----------
    @app_commands.command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: discord.Interaction):
        if not self.settings.is_setup:
            await interaction.response.send_message(
                "No comp running right now!", ephemeral=True
            )
            return
        await interaction.response.send_message(view=CompDetails(self.settings))

    # TODO: MAKE COMMANDS TO EDIT SETTINGS
    # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES

    # ---------- add puzzle ----------
    @app_commands.command(name="add_puzzle", description="Add puzzle to comp")
    @app_commands.describe(
        week="The week this puzzle is scheduled for",
        type="The type of the puzzle",
        image="URL to the image of the puzzle",
        answer="The answer to the puzzle",
        author="Author of the puzzle",
        link="Optional link to an interactive version",
    )
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: discord.Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
        image: str,
        answer: str,
        author: str,
        link: str | None = None,
    ):
        if not self.settings.is_setup:
            await interaction.response.send_message(
                "No comp running! Start a comp to add puzzles", ephemeral=True
            )
            return
        if week > self.settings.weeks:
            await interaction.response.send_message("Invalid week!", ephemeral=True)
            return
        if week < self.settings.week():
            await interaction.response.send_message(
                "Cannot add puzzle to a past week!", ephemeral=True
            )
            return

        release_time = self.settings.release_datetime(week, type)
        if release_time is None:
            await interaction.response.send_message(
                f"Unknown puzzle type! Valid types: {', '.join(self.settings.puzzle_types)}",
                ephemeral=True,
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

        await self.puzzles.add_puzzle(
            puzzle_id, image, answer, author, link, release_time
        )

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}\n"
            f"Puzzle will release on <t:{int(release_time.timestamp())}:F>"
        )

    # ---------- delete puzzle ----------
    @app_commands.command(
        name="delete_puzzle", description="Delete future puzzle from comp"
    )
    @app_commands.describe(
        week="The week the puzzle is scheduled for", type="The type of the puzzle"
    )
    # @commands.has_role(EXEC_ID)
    async def delete_puzzle(
        self,
        interaction: discord.Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp running!", ephemeral=True)
            return
        if week > self.settings.weeks:
            await interaction.response.send_message("Invalid week!", ephemeral=True)
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.followup.send(f"No puzzle exists for {puzzle_id}!")
            return
        if puzzle.released:
            await interaction.followup.send(
                "Cannot delete puzzle that has been released!"
            )
            return

        await self.puzzles.delete_puzzle(puzzle_id)
        await interaction.followup.send(f"Puzzle {puzzle_id} deleted!\n")

    # ---------- list puzzle ----------
    @app_commands.command(name="list_puzzles", description="Lists all puzzles in comp")
    async def list_puzzles(self, interaction: discord.Interaction):
        await interaction.response.defer()

        puzzles = await self.puzzles.get_puzzles()
        if not puzzles:
            await interaction.followup.send("No puzzles available!")
            return

        await interaction.followup.send(
            view=PuzzlePagesView(
                interaction, puzzles, self.settings.weeks, self.settings.week()
            )
        )

    # ---------- reschedule puzzle ----------
    @app_commands.command(
        name="reschedule_puzzle", description="Reschedules a puzzle release"
    )
    @app_commands.describe(
        week="The week of the puzzle needing rescheduling",
        type="The type of the puzzle needing rescheduling",
    )
    async def reschedule_puzzle(
        self,
        interaction: discord.Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp running!", ephemeral=True)
            return
        if week > self.settings.weeks:
            await interaction.response.send_message("Invalid week!", ephemeral=True)
            return

        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.response.send_message(
                f"No puzzle exists for {puzzle_id}!", ephemeral=True
            )
            return
        if puzzle.released:
            await interaction.response.send_message(
                "Cannot reschedule puzzle that has been released!", ephemeral=True
            )
            return

        modal = RescheduleModal(puzzle.release_time)
        await interaction.response.send_modal(modal)
        await modal.wait()
        if modal.value is None:
            return

        mi = modal.interaction
        new_dt = modal.value
        if error := time_error(new_dt, puzzle.release_time):
            await mi.response.send_message(error, ephemeral=True)
            return

        await mi.response.defer()
        await self.puzzles.update_release(puzzle_id, new_dt)
        ts = int(new_dt.timestamp())
        await mi.followup.send(
            f"Successfully changed release time of {puzzle_id} to <t:{ts}:F>!"
        )

        default = f"Week {week}'s {type} will now release at <t:{ts}:F> because of..."
        notice = MessageConfirm(mi, "Notify competitors?", default)
        if not await notice.prompt():
            return

        channel = self.bot.get_channel(int(self.settings.channel_id))
        if channel is None:
            await mi.followup.send(content="Couldn't find announcement channel!")
            return
        await channel.send(notice.text)
        await mi.followup.send(content="Notice of reschedule sent!")

    # ---------- autocomplete ----------
    async def type_autocomplete(
        self, _i: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=t, value=t)
            for t in self.settings.puzzle_types
            if current.lower() in t.lower()
        ][:25]

    add_puzzle.autocomplete("type")(type_autocomplete)
    delete_puzzle.autocomplete("type")(type_autocomplete)
    reschedule_puzzle.autocomplete("type")(type_autocomplete)


async def setup(bot):
    await bot.add_cog(Admin(bot))
