from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext.commands import Cog

from src.settings.settings import Settings
from src.repos.puzzle import PuzzleRepo
from src.views import ConfirmView, ListFilterView

TZ = ZoneInfo("Australia/Sydney")
DATE_FORMAT = "%d/%m/%Y"
DATETIME_FORMAT = "%d/%m/%Y %H:%M"

def add_settings_fields(settings: Settings, embed: nextcord.Embed) -> None:
    days = {d: p for d, p in settings.schedule.items() if p}
    schedule = f"{len(days)} puzzle days per week:\n" + "\n".join(
        f"**{d}:** {' or '.join(p)}" for d, p in days.items()
    )

    if settings.reminder is None:
        reminders = "Off"
    else:
        hours = int(settings.reminder.total_seconds() // 3600)
        reminders = f"{hours} hours before each release"

    release_time = settings.release_time.strftime("%H:%M")

    embed.add_field(name="⏳ Duration", value=f"{settings.weeks} weeks", inline=True)
    embed.add_field(name="⌚ Release time", value=release_time, inline=True)
    embed.add_field(name="📢 Channel", value=f"<#{settings.channel_id}>", inline=True)
    embed.add_field(name="🔔 Reminders", value=reminders, inline=True)
    embed.add_field(name="📅 Current schedule", value=schedule, inline=False)

class Admin(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = bot.settings
        self.puzzles = PuzzleRepo(bot.db)

    @Cog.listener()
    async def on_ready(self):
        print("Admin ready!")

    # ---------- start comp ----------
    @nextcord.slash_command(name="start_comp", description="Start a competition")
    # @commands.has_role(EXEC_ID)
    async def start_comp(
        self,
        interaction: nextcord.Interaction,
        name: str =nextcord.SlashOption(
            description="Just put the term the competition is running in (e.g. T3)",
            max_length=64,
        ),
        start_date: str = nextcord.SlashOption(
            description="The date of the first puzzle release. Should be a Monday. "
                        "Format: DD/MM (e.g. 25/12)",
            min_length=3,
            max_length=5,
        ),
    ):
        if self.settings.is_setup:
            await interaction.send(
                "Only 1 comp can run at a time! End comp to start new comp.",
                ephemeral=True
            )
            return

        now = datetime.now(TZ).date()
        try:
            start = datetime.strptime(f"{start_date}/{now.year}", DATE_FORMAT).date()
            if start < now:
                start = start.replace(year=now.year + 1)
        except ValueError:
            await interaction.send("Invalid start date!", ephemeral=True,)
            return
        if start.weekday() != 0:
            await interaction.send(
                f"You chose {start.strftime('%A')} {start.strftime(DATE_FORMAT)}"
                "but start date MUST be a monday (for now)!",
                ephemeral=True,
            )
            return

        name = f"{start.year} {name}"
        embed = nextcord.Embed(
            title=f"Start comp {name}?",
            color=nextcord.Color.random(),
        )
        end = start + timedelta(weeks=self.settings.weeks)
        embed.add_field(name="🟢 Start date", value=start.strftime(DATE_FORMAT), inline=True)
        embed.add_field(name="🔴 End date", value=end.strftime(DATE_FORMAT), inline=True)
        add_settings_fields(settings=self.settings, embed=embed)
        embed.set_footer(
            text=f"You can edit these settings by using /command blah blah. "
            "This will change all future comps"
        )

        view = ConfirmView(interaction)
        await interaction.send(embed=embed, view=view)
        await view.wait()

        if view.value is None:
            return

        if not view.value:
            await interaction.edit_original_message(
                content="❌ Setup cancelled.", embed=None, view=None,
            )
            return

        # Check that a different comp hadn't just begun
        if not self.settings.start(name, start):
            await interaction.edit_original_message(
                content="Another comp has already started!", embed=None, view=None
            )
            return

        embed.title = f"✅ The {name} WOPC is setup!"
        embed.add_field(name="📍 Status", value=self.settings.status, inline=False)

        # Setup tasks loop

        await interaction.edit_original_message(embed=embed, view=None)

    # ---------- end comp ----------
    @nextcord.slash_command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(
        self,
        interaction: nextcord.Interaction
    ):
        if not self.settings.end():
            await interaction.send("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        await interaction.send("Comp ended.")

    # ---------- comp details ----------
    @nextcord.slash_command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: nextcord.Interaction):
        if not self.settings.is_setup:
            await interaction.send("No comp running right now!", ephemeral=True)
            return

        embed = nextcord.Embed(
            title=f"🏆 Comp {self.settings.name}",
            color=nextcord.Color.random(),
        )
        embed.add_field(
            name="🟢 Start date",
            value=self.settings.start_date.strftime(DATE_FORMAT),
            inline=True
        )
        embed.add_field(
            name="🔴 End date",
            value=self.settings.end_date.strftime(DATE_FORMAT),
            inline=True
        )
        add_settings_fields(settings=self.settings, embed=embed)
        embed.add_field(name="📍 Status", value=self.settings.status, inline=False)
        embed.set_footer(text="Edit comp settings by using /command.")
        await interaction.send(embed=embed)

    # TODO: MAKE COMMANDS TO EDIT SETTINGS
    # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES

    # # ---------- Helper function for autocomplete ----------
    # async def _puzzle_types(self, interaction: nextcord.Interaction, current: str):
    #     types = [t for t in self.settings.puzzle_types if current.lower() in t.lower()]
    #     await interaction.response.send_autocomplete(types[:25])
    
    # ---------- add puzzle ----------
    @nextcord.slash_command(name="add_puzzle", description="Add puzzle to comp")
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: nextcord.Interaction,
        image: str = nextcord.SlashOption(description="URL to the image of the puzzle"),
        answer: str = nextcord.SlashOption(description="The answer to the puzzle"),
        puzzle_type: str = nextcord.SlashOption(description="The type of puzzle"),
        author: str = nextcord.SlashOption(description="Author of puzzle"),
        week: int = nextcord.SlashOption(
            description="The week this puzzle will be scheduled for",
            # default=settings.week,
            min_value=1,
            max_value=52,
        ),
        link: str = nextcord.SlashOption(
            description="A link to an interactive version",
            default=None
        ),
    ):
        if not self.settings.is_setup:
            await interaction.send("No comp running! Start a comp to add puzzles", ephemeral=True)
            return

        if week > self.settings.weeks:
            await interaction.send("Invalid week!", ephemeral=True)
            return

        release_time = self.settings.release_datetime(week, puzzle_type)
        if release_time is None:
            await interaction.send(
                f"Unknown puzzle type! Valid types: {', '.join(self.settings.puzzle_types)}",
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{puzzle_type}"

        if not await self.puzzles.add_puzzle(
            puzzle_id, image, answer, author, link, release_time
        ):
            await interaction.followup.send(
                f"Puzzle for Week {week} {puzzle_type} already exists!"
            )
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}\n"
            f"Puzzle will release at <t:{int(release_time.timestamp())}:f>"
        )

    # @add_puzzle.on_autocomplete("puzzle_type")
    # async def add_ac(self, interaction: nextcord.Interaction, current: str):
    #     await self._puzzle_types(interaction, current)

    # ---------- delete puzzle ----------
    @nextcord.slash_command(name="delete_puzzle", description="Delete future puzzle from comp")
    # @commands.has_role(EXEC_ID)
    async def delete_puzzle(
        self,
        interaction: nextcord.Interaction,
        week: int = nextcord.SlashOption(
            description="The week this puzzle will be scheduled for",
            min_value=1,
            max_value=52,
        ),
        puzzle_type: str = nextcord.SlashOption(description="The type of puzzle"),
    ):
        if not self.settings.is_setup:
            await interaction.send("No comp running! No puzzles to delete", ephemeral=True)
            return
        if week > self.settings.weeks:
            await interaction.send("Invalid week!", ephemeral=True)
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{puzzle_type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.followup.send(
                f"No puzzle exists for {puzzle_id}!"
            )
            return
        if puzzle.released:
            await interaction.followup.send(f"Cannot delete puzzle that has been released!")
            return

        await self.puzzles.delete_puzzle(puzzle_id)
        await interaction.followup.send(f"Puzzle {puzzle_id} deleted!\n")

    # @delete_puzzle.on_autocomplete("puzzle_type")
    # async def delete_ac(self, interaction: nextcord.Interaction, current: str):
    #     await self._puzzle_types(interaction, current)

    # ---------- list puzzle ----------
    @nextcord.slash_command(name="list_puzzles", description="Lists all puzzles in comp")
    async def list_puzzles(
        self,
        interaction: nextcord.Interaction,
    ):
        await interaction.response.defer()

        puzzles = await self.puzzles.get_puzzles()
        if not puzzles:
            await interaction.followup.send("No puzzles available!")
            return

        view = ListFilterView(puzzles)
        await interaction.followup.send(embed=view.pages[0], view=view)

    # ---------- reschedule puzzle ----------
    @nextcord.slash_command(name="reschedule_puzzle", description="Reschedules a puzzle release")
    async def reschedule_puzzle(
        self,
        interaction: nextcord.Interaction,
        week: int = nextcord.SlashOption(description="The week of the puzzle needing rescheduling"),
        puzzle_type: str = nextcord.SlashOption(description="The type of the puzzle needing rescheduling"),
        date: str = nextcord.SlashOption(description="The new release date. Format: DD/MM (e.g. 25/12)", default=None),
        time: str = nextcord.SlashOption(description="The new release time. Format: HH:MM (e.g. 17:00)", default=None),
        year: str = nextcord.SlashOption(description="If somehow there is a hunt going on during new years", default=None),
    ):
        if not self.settings.is_setup:
            await interaction.send("No comp running! No puzzles to delete", ephemeral=True)
            return
        if week > self.settings.weeks:
            await interaction.send("Invalid week!", ephemeral=True)
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{puzzle_type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)

        if puzzle is None:
            await interaction.followup.send(
                f"No puzzle exists for {puzzle_id}!"
            )
            return
        if puzzle.released:
            await interaction.followup.send(f"Cannot reschedule puzzle that has been released!")
            return

        now = datetime.now(TZ).date()
        if not date:
            date = puzzle.release_time.astimezone(TZ).strftime("%d/%m")
        if not time:
            time = puzzle.release_time.astimezone(TZ).strftime("%H:%M")
        if not year:
            year = puzzle.release_time.astimezone(TZ).strftime("%Y")
        try:
            new_time = datetime.strptime(f"{date}/{year} {time}", DATETIME_FORMAT).replace(tzinfo=TZ)
            if new_time.date() < now:
                await interaction.send("New time must be in the future!", ephemeral=True)
                return
            if new_time == puzzle.release_time:
                await interaction.send("No modification to time given!", ephemeral=True)
                return
        except ValueError as e:
            print(repr(e))
            await interaction.send("Invalid start date!", ephemeral=True)
            return

        if puzzle.week != self.settings.week(new_time.date()):
            await interaction.followup.send(f"You can (for now) only change to sometime in the same week!")
            return

        await self.puzzles.update_release(puzzle_id, new_time)
        await interaction.followup.send(f"Successfully changed release time of {puzzle_id} to <t:{int(new_time.timestamp())}:f>!")
        view = ConfirmView(interaction)
        prompt = await interaction.channel.send(f"Would you also like to notify the competitors?", view=view)
        await view.wait()
        
        if view.value is None:
            return

        if not view.value:
            await prompt.edit(content=f"No notification of reschedule sent", view=None)
            return

        channel = self.bot.get_channel(int(self.settings.channel_id))
        if channel is None:
            return
        await channel.send(f"Week {week}'s {puzzle_type} has been rescheduled to release at <t:{int(new_time.timestamp())}:f>!")
        await prompt.edit(content=f"Notification of reschedule sent!", view=None)

        ### TODO: OPTION TO WRITE A LITTLE MESSAGE

def setup(bot):
    bot.add_cog(Admin(bot))
