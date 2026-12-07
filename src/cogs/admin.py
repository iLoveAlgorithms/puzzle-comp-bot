from dataclasses import replace
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.config import config
from src.helpers.comp import load_comp, save_comp, clear_comp

from src.interactors.puzzle import db_add_puzzle

WOPC_CHANNEL_ID = config["WOPC_CHANNEL_ID"]
TZ = ZoneInfo("Australia/Sydney")

# currently the only way for the slash choices to work. Find a way to make schedule edits not need restart
PUZZLE_TYPES = load_comp().puzzle_types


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
        if load_comp().active:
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
            title=f"Start {name} comp?",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="👀 Start date", value=start.strftime("%d/%m/%Y"), inline=True)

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

        # Check that a different comp hasn't just begin
        comp = load_comp()
        if comp.active:
            await interaction.edit_original_message(
                content="Another comp has already started!", embed=None, view=None
            )
            return

        channel = WOPC_CHANNEL_ID.id if hasattr(WOPC_CHANNEL_ID, "id") else 0
        save_comp(replace(comp, name=name, start_date=start))

        # Setup tasks loop
        days = {d: p for d, p in comp.schedule.items() if p}
        schedule = f"{len(days)} puzzle days per week:\n" + "\n".join(
            f"**{d}:** {' or '.join(p)}" for d, p in days.items()
        )

        if comp.reminder is None:
            reminders = "Off"
        else:
            reminders = f"Sent {int(comp.reminder.total_seconds() // 3600)}h before each release"

        embed.title = f"✅ The {name} WOPC is setup!"
        embed.add_field(name="⏳ Duration", value=f"{comp.weeks} weeks", inline=True)
        embed.add_field(name="⌚ Release time", value=comp.release_time.strftime("%H:%M"), inline=True)
        embed.add_field(name="📢 Channel", value=f"<#{WOPC_CHANNEL_ID}>", inline=True)
        embed.add_field(name="📅 Current schedule", value=schedule, inline=False)
        embed.add_field(name="🔔 Reminders", value=reminders, inline=False)
        embed.set_footer(text=f"You can edit these defaults by using /command blah blah. This will change all future comps")
        await interaction.edit_original_message(embed=embed, view=None)

    # ---------- end comp ----------
    @nextcord.slash_command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(
        self,
        interaction: nextcord.Interaction
    ):
        if not clear_comp(load_comp()):
            await interaction.send("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        await interaction.send("Comp ended.")

    # ---------- comp details ----------
    @nextcord.slash_command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: nextcord.Interaction):
        comp = load_comp()
        if not comp.active:
            await interaction.send("No comp running right now!", ephemeral=True)
            return

        week = comp.week()
        status = f"Week {week} of {comp.weeks}" if week else "Not running (not started or finished)"

        if comp.reminder is None:
            reminder_text = "Off"
        else:
            hours = int(comp.reminder.total_seconds() // 3600)
            reminder_text = f"{hours}h before each release"

        embed = nextcord.Embed(
            title=f"🏆 {comp.name} WOPC",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="🟢 Starts", value=comp.start_date.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="🔴 Ends", value=comp.end_date.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="📢 Channel", value=f"<#{WOPC_CHANNEL_ID}>", inline=True)
        embed.add_field(name="🕔 Release time", value=comp.release_time.strftime("%H:%M"), inline=True)
        embed.add_field(name="🔔 Alert", value=reminder_text, inline=True)
        embed.set_footer(text=status)
        await interaction.send(embed=embed)

        # TODO: MAKE THE NEXT INPUTS FIELDS THAT CHANGE IN EMBED INSTEAD
        # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES

    # ---------- comp details ----------
    @nextcord.slash_command(name="add_puzzle", description="Add puzzle to comp")
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: nextcord.Interaction,
        image: nextcord.Attachment = nextcord.SlashOption(
            description="Image of the puzzle"
        ),
        answer: str = nextcord.SlashOption(
            description="The answer to the puzzle"
        ),
        puzzle_type: str = nextcord.SlashOption(
            description="The type of puzzle",
            choices=PUZZLE_TYPES
        ),
        author: str = nextcord.SlashOption(
            description="Author of puzzle"
        ),
        week: int = nextcord.SlashOption(
            description="The week this puzzle will be scheduled for (Default current week)",
            # default=None,
            min_value=1,
            max_value=52,
        ),
        link: str = nextcord.SlashOption(
            description="A link to an interactive puzzle",
            default=None
        ),
    ):

        comp = load_comp(comp)
        if not comp.active:
            await interaction.send("No comp running! Start a comp to add puzzles", ephemeral=True)
            return

        if week < 1 or week > comp.weeks:
            await interaction.send("Week value out of range for comp!", ephemeral=True)
            return
            # week = max(comp.week(), 1)

        await interaction.response.defer()
        puzzle_id = f"{comp.name}_W{week}_{puzzle_type}"
        # print("Exec wants to make puzzle", interaction, image, type)
        # await interaction.send("foo")

        # TODO: Write create_puzzle in interactors/puzzle.py
        # TODO: save the image as an image link
        if not await db_add_puzzle(self.bot.db, puzzle_id, image.url, answer, author, link):
            await interaction.followup.send(f"Puzzle for Week {week} {puzzle_type} already exists!")
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}"
        )

def setup(bot):
    bot.add_cog(Admin(bot))
