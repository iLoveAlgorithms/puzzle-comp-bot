from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.config import config
from src.helpers.settings import Settings

from src.interactors.puzzle import db_add_puzzle

WOPC_CHANNEL_ID = config["WOPC_CHANNEL_ID"]
TZ = ZoneInfo("Australia/Sydney")

settings = Settings()

def add_settings_fields(settings: Settings, embed: nextcord.Embed) -> None:
    days = {d: p for d, p in settings.schedule.items() if p}
    schedule = f"{len(days)} puzzle days per week:\n" + "\n".join(
        f"**{d}:** {' or '.join(p)}" for d, p in days.items()
    )

    if settings.reminder is None:
        reminders = "Off"
    else:
        reminders = f"Sent {int(settings.reminder.total_seconds() // 3600)}h before each release"

    embed.add_field(name="⏳ Duration", value=f"{settings.weeks} weeks", inline=True)
    embed.add_field(name="⌚ Release time", value=settings.release_time.strftime("%H:%M"), inline=True)
    embed.add_field(name="📢 Channel", value=f"<#{WOPC_CHANNEL_ID}>", inline=True)
    embed.add_field(name="🔔 Reminders", value=reminders, inline=True)
    embed.add_field(name="📅 Current schedule", value=schedule, inline=False)

class ConfirmView(nextcord.ui.View):
    def __init__(self, interaction: nextcord.Interaction, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.value: bool | None = None
    
    async def interaction_check(self, presser: nextcord.Interaction) -> bool:
        if presser.user.id != self.interaction.user.id:
            await presser.send("Only user who ran can respond", ephemeral=True)
            return False
        return True

    @nextcord.ui.button(label="Accept", style=nextcord.ButtonStyle.green)
    async def accept(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.value = True
        await interaction.response.defer()
        self.stop()

    @nextcord.ui.button(label="Cancel", style=nextcord.ButtonStyle.red)
    async def cancel(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.value = False
        await interaction.response.defer()
        self.stop()

    async def on_timeout(self):
        await self.interaction.edit_original_message(
            content="Command timed out! No action performed",
            embed=None,
            view=None,
        )

class Admin(Cog):
    def __init__(self, bot):
        self.bot = bot

        self.datetime_format = "%d/%m/%Y %H:%M"

    @Cog.listener()
    async def on_ready(self):
        print("Admin ready!")

    # ---------- the daily task ----------
    # @tasks.loop(time=time(hour=17, minute=0, tzinfo=TZ))
    # async def reminder(self):
    #     today = datetime.now(TZ).date()
    #     tag = make_tag_from_date_week_yr_etc.
    #     puzzles = get_puzzle()
    #
    # @daily_reminder.before_loop
    # async def before_daily_reminder(self):
    #     await self.bot.wait_until_ready()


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
        if settings.active:
            await interaction.send("Only 1 comp can run at a time!", ephemeral=True)
            return

        now = datetime.now(TZ).date()
        try:
            start = datetime.strptime(f"{start_date}/{now.year}", "%d/%m/%Y").date()
            if start < now:
                start = start.replace(year=now.year + 1)
        except ValueError:
            await interaction.send("Invalid start date!", ephemeral=True,)
            return

        name = f"{start.year}_{name.replace(' ', '_')}"

        embed = nextcord.Embed(
            title=f"Start comp {name}?",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="🟢 Start date", value=start.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="🔴 End date", value=(start + timedelta(weeks=settings.weeks)).strftime("%d/%m/%Y"), inline=True)
        add_settings_fields(settings=settings, embed=embed)
        embed.set_footer(text=f"You can edit these settings by using /command blah blah. This will change all future comps")

        view = ConfirmView(interaction)

        await interaction.send(embed=embed, view=view)
        await view.wait()

        if view.value is None:
            return

        if not view.value:
            await interaction.edit_original_message(
                content="❌ Setup cancelled.",
                embed=None,
                view=None,
            )
            return

        # Check that a different comp hadn't just begun
        if not settings.start(name, start):
            await interaction.edit_original_message(
                content="Another comp has already started!", embed=None, view=None
            )
            return

        embed.title = f"✅ The {name} WOPC is setup!"

        # Setup tasks loop

        await interaction.edit_original_message(embed=embed, view=None)

    # ---------- end comp ----------
    @nextcord.slash_command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(
        self,
        interaction: nextcord.Interaction
    ):
        if not settings.end():
            await interaction.send("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        await interaction.send("Comp ended.")

    # ---------- comp details ----------
    @nextcord.slash_command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: nextcord.Interaction):
        if not settings.active:
            await interaction.send("No comp running right now!", ephemeral=True)
            return

        week = settings.week()
        now = datetime.now(TZ).date()
        if week:
            status = f"Week {week} of {settings.weeks}"
        elif now < settings.start_date:
            status = f"Comp has not started!"
        else:
            status = f"Comp has already finished!"


        embed = nextcord.Embed(
            title=f"🏆 Comp {settings.name}",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="🟢 Start date", value=settings.start_date.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="🔴 End date", value=settings.end_date.strftime("%d/%m/%Y"), inline=True)
        add_settings_fields(settings=settings, embed=embed)
        embed.add_field(name="📍 Status", value=status, inline=False)
        embed.set_footer(text="Edit comp settings by using /command.")
        await interaction.send(embed=embed)

    # TODO: MAKE COMMANDS TO EDIT SETTINGS
    # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES

    # ---------- comp details ----------
    @nextcord.slash_command(name="add_puzzle", description="Add puzzle to comp")
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: nextcord.Interaction,
        image: str = nextcord.SlashOption(
            description="URL to the image of the puzzle"
        ),
        answer: str = nextcord.SlashOption(
            description="The answer to the puzzle"
        ),
        puzzle_type: str = nextcord.SlashOption(
            description="The type of puzzle",
        ),
        author: str = nextcord.SlashOption(
            description="Author of puzzle"
        ),
        week: int = nextcord.SlashOption(
            description="The week this puzzle will be scheduled for (Default current week)",
            # default=settings.week,
            min_value=1,
            max_value=settings.weeks,
        ),
        link: str = nextcord.SlashOption(
            description="A link to an interactive version",
            default=None
        ),
    ):
        if not settings.active:
            await interaction.send("No comp running! Start a comp to add puzzles", ephemeral=True)
            return

        # if not settings.week: # TODO: OR PUZZLE ALREADY EXISTS
        #     await interaction.send("Invalid week!", ephemeral=True)
        #     return
        

        if puzzle_type not in settings.puzzle_types:
            await interaction.send(
                f"Unknown puzzle type! Valid types: {', '.join(settings.puzzle_types)}",
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        puzzle_id = f"{settings.name}_W{week}_{puzzle_type}"
        print("Exec wants to make puzzle", interaction, image, type)
        # await interaction.send("foo")

        # TODO: Write create_puzzle in interactors/puzzle.py
        # TODO: save the image as an image link
        if not await db_add_puzzle(self.bot.db, puzzle_id, image, answer, author, link):
            await interaction.followup.send(f"Puzzle for Week {week} {puzzle_type} already exists!")
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}"
        )

    @add_puzzle.on_autocomplete("puzzle_type")
    async def puzzle_type_autocomplete(self, interaction: nextcord.Interaction, current: str):
        types = [t for t in settings.puzzle_types if current.lower() in t.lower()]
        await interaction.response.send_autocomplete(types[:25])

def setup(bot):
    bot.add_cog(Admin(bot))
