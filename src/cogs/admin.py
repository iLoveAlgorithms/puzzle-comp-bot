from datetime import datetime, timedelta
from typing import Optional

import discord
from discord import app_commands
from discord.ext.commands import Cog

from src.utils.timeutil import now, TZ, DAYS, DATE_FORMAT
from src.repos.puzzle import PuzzleRepo
from src.views import TextConfirm, MessageConfirm, CompConfirm, CompDetails, ListFilterView

DAY_CHOICES = [app_commands.Choice(name=d, value=i) for i, d in enumerate(DAYS)]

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
        start_date="Date of the first puzzle release. Must be a Monday. Format: DD/MM (e.g. 25/12)"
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
                ephemeral=True
            )
            return

        today = now().date()
        try:
            start = datetime.strptime(f"{start_date}/{today.year}", DATE_FORMAT).date()
            if start < today:
                start = start.replace(year=today.year + 1)
        except ValueError:
            await interaction.response.send_message("Invalid start date!", ephemeral=True,)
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
            await interaction.followup.send(content="Not started since different comp has begun!")
            return

        await interaction.followup.send(
            f"## ✅ {name} WOPC is setup!\n"
            f"**Status: {self.settings.status_text}\n"
            "Make sure to add puzzles!**")
        # TODO Setup tasks loop

    # ---------- end comp ----------
    @app_commands.command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(self, interaction: discord.Interaction):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        if not await TextConfirm(interaction,
            "Are you sure you want to end comp?\n"
            f"**Status: {self.settings.status_text}**\n"
        ).prompt():
            return
        self.settings.end()
        await interaction.followup.send("Comp ended.")

    # ---------- comp details ----------
    @app_commands.command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: discord.Interaction):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp running right now!", ephemeral=True)
            return

        await interaction.response.send_message(view=CompDetails(self.settings))
    # TODO: MAKE COMMANDS TO EDIT SETTINGS
    # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES
    
    # ---------- add puzzle ----------
    @app_commands.command(name="add_puzzle", description="Add puzzle to comp")
    @app_commands.describe(
        image="URL to the image of the puzzle",
        answer="The answer to the puzzle",
        type="The type of the puzzle",
        author="Author of the puzzle",
        week="The week this puzzle is scheduled for",
        link="Optional link to an interactive version",
    )
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: discord.Interaction,
        image: str,
        answer: str,
        type: str,
        author: str,
        week: app_commands.Range[int, 1, 52],
        link: Optional[str] = None,
    ):
        if not self.settings.is_setup:
            await interaction.response.send_message("No comp running! Start a comp to add puzzles", ephemeral=True)
            return
        if week > self.settings.weeks:
            await interaction.response.send_message("Invalid week!", ephemeral=True)
            return

        release_time = self.settings.release_datetime(week, type)
        if release_time is None:
            await interaction.response.send_message(
                f"Unknown puzzle type! Valid types: {', '.join(self.settings.puzzle_types)}",
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        if release_time <= now():
            if not await TextConfirm(interaction,
                    "⚠️ The release time is in the past, so the puzzle will release immediately!\n"
                    "Are you sure you wish to proceed?"
                ).prompt():
                    return
            release_time = now()

        puzzle_id = f"W{week}_{type}"
        if not await self.puzzles.add_puzzle(
            puzzle_id, image, answer, author, link, release_time
        ):
            await interaction.followup.send(
                f"Puzzle for Week {week} {type} already exists!"
            )
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}\n"
            f"Puzzle will release at <t:{int(release_time.timestamp())}:f>"
        )

    # ---------- delete puzzle ----------
    @app_commands.command(name="delete_puzzle", description="Delete future puzzle from comp")
    @app_commands.describe(
        week="The week the puzzle is scheduled for",
        type="The type of the puzzle"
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
            await interaction.followup.send("Cannot delete puzzle that has been released!")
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

        view = ListFilterView(puzzles)
        await interaction.followup.send(embed=view.pages[0], view=view)

    # ---------- reschedule puzzle ----------
    @app_commands.command(name="reschedule_puzzle", description="Reschedules a puzzle release")
    @app_commands.describe(
        week="The week of the puzzle needing rescheduling",
        type="The type of the puzzle needing rescheduling",
        day="The new release day (in the same week)",
        time="The new release time. Format: HH:MM (e.g. 17:00)",
    )
    @app_commands.choices(day=DAY_CHOICES)
    async def reschedule_puzzle(
        self,
        interaction: discord.Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
        day: Optional[app_commands.Choice[int]] = None,
        time: Optional[app_commands.Range[str, 3, 5]] = None,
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
            await interaction.followup.send("Cannot reschedule puzzle that has been released!")
            return

        old = puzzle.release_time.astimezone(TZ)
        new_date = self.settings.week_start(week) + timedelta(days=day.value) if day else old.date()
        try:
            new_time = datetime.strptime(time, "%H:%M").time() if time else old.time()
        except ValueError:
            await interaction.followup.send("Invalid time! Use HH:MM (e.g. 17:00)")
            return

        new_dt = datetime.combine(new_date, new_time, tzinfo=TZ)
        if new_dt <= now():
            await interaction.followup.send("New time must be in the future!")
            return
        if new_dt == puzzle.release_time:
            await interaction.followup.send("No modification to time given!")
            return

        await self.puzzles.update_release(puzzle_id, new_dt)
        ts = int(new_dt.timestamp())
        await interaction.followup.send(f"Successfully changed release time of {puzzle_id} to <t:{ts}:f>!")

        default = f"Week {week}'s {type} will now release at <t:{ts}:F> because of..."
        notice = MessageConfirm(interaction, "Notify competitors?", default)
        if not await notice.prompt():
            return

        channel = self.bot.get_channel(int(self.settings.channel_id))
        if channel is None:
            await interaction.followup.send(content="Couldn't find announcement channel!")
            return
        await channel.send(notice.text)
        await interaction.followup.send(content="Notice of reschedule sent!")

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
