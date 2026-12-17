from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext.commands import Cog

from src.settings.settings import Settings
from src.repos.puzzle import PuzzleRepo
from src.views.confirm import ConfirmView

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
            start = datetime.strptime(f"{start_date}/{now.year}", "%d/%m/%Y").date()
            if start < now:
                start = start.replace(year=now.year + 1)
        except ValueError:
            await interaction.send("Invalid start date!", ephemeral=True,)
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
            value=self.settings.start_date.strftime("%d/%m/%Y"),
            inline=True
        )
        embed.add_field(
            name="🔴 End date",
            value=self.settings.end_date.strftime("%d/%m/%Y"),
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
            f"Puzzle will release at {release_time.strftime(DATETIME_FORMAT)}"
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
        week: int = nextcord.SlashOption(default=None),
        puzzle_type: str =nextcord.SlashOption(description="The type of puzzle", default=None),
    ):
        PUZZLES_PER_PAGE = 10
        puzzles = await self.puzzles.list_puzzles(week, puzzle_type)
        num_puzzles = len(puzzles)
        if len(num_puzzles) == 0:
            await interaction.followup.send(f"No puzzles fit the criteria!")
            return

        num_pages = (num_puzzles + PUZZLES_PER_PAGE - 1) // PUZZLES_PER_PAGE

        puzzle_pages = [
            nextcord.embed(
                title="Puzzles",
                description="All puzzles",
                color=nextcord.Color.random(),
            ) for _ in range(num_pages)
        ]
        puzzle_text = [("", "", "") for _ in range(num_pages)]

        for i, puz in enumerate(puzzles.values):
            puzzle_id, image_url, answer, author, link, release_time, released = puz

            id_str, ans_str, release_str = puzzle_text[ i // PUZZLES_PER_PAGE]

            id_str += f"[{puzzle_id} by by {author}]({image_url})"
            if link is not None:
                id_str += f" [Interactive link:]({link})"
            id_str += "\n"

            ans_str += answer

            ESC = "\u001b"
            RED, YELLOW, GREEN, GRAY  = f"{ESC}[31m", f"{ESC}[33m", f"{ESC}[32m", f"{ESC}[30m"

            now = datetime.now(TZ)
            if release_time < now and not released:
                release_str += f"{RED}"
            elif release_time < now and not released:
                release_str += f"{GRAY}"
            elif release_time < now + self.settings.reminder:
                release_str += f"{YELLOW}"
            else:
                release_str += f"{GREEN}"
            
            release_str += {release_time.strftime(DATETIME_FORMAT)}

            puzzle_text[ i // PUZZLES_PER_PAGE] = (id_str, ans_str, release_str)

        for page_num, page in enumerate(puzzle_pages):
            page.add_field(name="Puzzle", value = puzzle_text[page_num][0])
            page.add_field(name="Answer", value = puzzle_text[page_num][1])
            page.add_field(name="Release time", value = puzzle_text[page_num][2])

        await interaction.followup.send(
            embed=puzzle_pages[0], view=(puzzle_pages)
        )

        
        
def setup(bot):
    bot.add_cog(Admin(bot))
