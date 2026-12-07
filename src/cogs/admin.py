from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.config import config
from src.interactors.comp import get_comp, set_comp, clear_comp
from src.interactors.puzzle import add_puzzle

TZ = ZoneInfo("Australia/Sydney")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

WOPC_CHANNEL_ID = config["WOPC_CHANNEL_ID"]
DEFAULT_RELEASE_TIME = "17:00"
DEFAULT_NUM_WEEKS = 10
# TODO: MOVE TO DB FOR PERSISTENCE
RELEASE_SCHEDULE = {
    "Monday": ["Logic", "Rebus"],
    "Wednesday": ["Cryptic"],
    "Friday": ["Minipuzz"],
}
# TODO: MAKE THIS DYNAMIC EVENTUALLY
PUZZLE_TYPES = ["Logic", "Rebus", "Cryptic", "Minipuzz"]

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
            max_length=64,
        ),
        start_date: str = nextcord.SlashOption(
            description="The date of the first puzzle release. Should be a Monday. "
                        "Format: DD/MM (e.g. 25/12)",
            min_length=3,
            max_length=5,
        ),
        # TODO: MAKE THE NEXT INPUTS FIELDS THAT CHANGE IN EMBED INSTEAD
        # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES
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
            default=WOPC_CHANNEL_ID,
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
        comp_id = f"{now.year} {name}"

        embed = nextcord.Embed(
            title=f"Confirm start of {comp_id} comp?",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="👀 Start date", value=start.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="⏳ Duration", value=f"{weeks} weeks", inline=True)
        embed.add_field(name="⌚ Release time", value=release.strftime("%H:%M"), inline=True)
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

        # TODO: MOVE schedule logic to db so future generations can change
        if not await set_comp(self.bot.db, comp_id, channel_id, start, end, release):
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
            await interaction.send("No comp to end!", ephemeral=True)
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
        type: str = nextcord.SlashOption(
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

        comp = await get_comp(self.bot.db)
        if comp is None:
                await interaction.send("No comp running! Start a comp to add puzzles", ephemeral=True)
                return
        await interaction.response.defer()

        # if week is None:
        #     week = max(comp.week(), 1)

        puzzle_id = f"{comp.name}_W{week}_{type}"
        # print("Exec wants to make puzzle", interaction, image, type)
        # await interaction.send("foo")

        # TODO: Write create_puzzle in interactors/puzzle.py
        # TODO: save the image as an image link
        if not await add_puzzle(self.bot.db, puzzle_id, image.url, answer, author, link):
            await interaction.send(f"Puzzle for Week {week} {type} already exists!")
            return

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}"
        )

def setup(bot):
    bot.add_cog(Admin(bot))
