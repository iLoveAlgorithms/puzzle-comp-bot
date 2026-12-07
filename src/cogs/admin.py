from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.config import config
from src.interactors.admin import get_comp, set_comp, clear_comp

TZ = ZoneInfo("Australia/Sydney")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COMP_CHANNEL_ID = config["COMP_CHANNEL_ID"]
# TODO: MOVE TO DB FOR PERSISTENCE
RELEASE_SCHEDULE = {
    "Monday": ["logic", "rebus"],
    "Wednesday": ["cryptic"],
    "Friday": ["minipuzz"],
}

class ConfirmView(nextcord.ui.View):
    def __init__(self, interaction: nextcord.Interaction, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.original = interaction
        self.value: bool | None = None
    
    async def interaction_check(self, interaction: nextcord.Interaction) -> bool:
        if interaction.user.id != self.original.user.id:
            await interaction.send("Only user who ran can respond", ephemeral=True)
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
        await self.original.edit_original_message(
            content="Command timed out! No action performaed",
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
            max_length=255,
        ),
        start_date: str = nextcord.SlashOption(
            description="The date of the first puzzle release. Format: DD/MM (e.g. 25/12)",
            min_length=3,
            max_length=5,
        ),
        weeks: int = nextcord.SlashOption(
            description="The number of weeks competition will run (Default 10)",
            default=10,
            min_value=1,
            max_value=52,
        ),
        release_time: str =  nextcord.SlashOption(
            description="The default release time. Format: hh:mm (Default 17:00)",
            default="17:00",
            min_length=4,
            max_length=5,
        ),
        channel: nextcord.TextChannel = nextcord.SlashOption(
            description="Channel where the puzzles are released (Default #online-puzzle-comp)",
            default=COMP_CHANNEL_ID,
            channel_types=[nextcord.ChannelType.text],
        ),
    ):
        if await get_comp(self.bot.db):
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

        try:
            release = datetime.strptime(release_time, "%H:%M").time()
        except ValueError:
            await interaction.send("Invalid release timee!", ephemeral=True,)
            return

        end = start + timedelta(weeks=weeks)
        channel_id = channel.id if hasattr(channel, "id") else int(channel)
        name = f"{now.year} {name}"

        embed = nextcord.Embed(
            title=f"Confirm start of {name} comp?",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="👀 Start date", value=start.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="⏳ Duration", value=f"{weeks} weeks", inline=True)
        embed.add_field(name="⌚ Default release time", value=release.strftime("%H/%M"), inline=True)
        embed.add_field(name="📢 Channel", value=f"<#{channel_id}>", inline=True)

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

        # TODO: MOVE schedule logic to db to keep persistence
        if not await set_comp(self.bot.db, name, channel_id, start, end, release):
            await interaction.edit_original_message(
                content="Another comp has already started!",
                embed=None,
                view=None,
            )
            return

        # Setup tasks loop

        schedule = (
            f"{len(RELEASE_SCHEDULE)} puzzles will be released per week:\n" +
            f"\n".join(f"**{day}:** {' or '.join(puzzles)}"
                for day, puzzles in RELEASE_SCHEDULE.items()
            )
        )

        embed.title = f"✅ The {name} WOPC is setup!"
        embed.add_field(name="📅 Current schedule", value=schedule, inline=False)
        embed.add_field(name="🔔 Reminders", value="Reminders are sent the day before release", inline=False)
        embed.set_footer(text=f"You can edit this by using /command blah blah")
        await interaction.edit_original_message(embed=embed, view=None)

    # ---------- end comp ----------
    @nextcord.slash_command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(
        self,
        interaction: nextcord.Interaction
    ):
        if not await clear_comp(self.bot.db):
            await interaction.send("No comp running!", ephemeral=True)
            return

        # self.schedule_reminder(None)
        await interaction.send("Comp ended.")

    # ---------- comp details ----------
    @nextcord.slash_command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: nextcord.Interaction):
        comp = await get_comp(self.bot.db)
        if comp is None:
            await interaction.send("No comp running right now!", ephemeral=True)
            return

        if comp.alert is None:
            alert_text = "Off"
        else:
            hours = int(comp.alert.total_seconds() // 3600)
            alert_text = f"{hours}h before each release"

        embed = nextcord.Embed(
            title=f"🏆 {comp.name} WOPC",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="🟢 Starts", value=comp.start_date.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="🔴 Ends", value=comp.end_date.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="📢 Channel", value=f"<#{comp.channel_id}>", inline=True)
        embed.add_field(name="🕔 Release time", value=comp.release_time.strftime("%H:%M"), inline=True)
        embed.add_field(name="🔔 Alert", value=alert_text, inline=True)
        await interaction.send(embed=embed)

    # @nextcord.slash_command(name="add_puzzle", description="Add puzzle to comp")
    # # @commands.has_role(EXEC_ID)
    # async def add_puzzle(
    #     self,
    #     interaction: nextcord.Interaction,
    #     name: str,
    # ):
    #     print("Exec wants to make puzzle", interaction, name)
    #     await interaction.send("foo")


def setup(bot):
    bot.add_cog(Admin(bot))
