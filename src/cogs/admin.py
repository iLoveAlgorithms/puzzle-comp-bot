from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import nextcord
from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.config import config


TZ = ZoneInfo("Australia/Sydney")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COMP_CHANNEL_ID = config["COMP_CHANNEL_ID"]

class ConfirmView(nextcord.ui.View):
    def __init__(self, interaction: nextcord.Interaction, timeout: float = 10):
        super().__init__(timeout=timeout)
        self.original = interaction
        self.value: bool | None = None
    
    async def interaction_check(self, interaction: nextcord.Interaction) -> bool:
        if interaction.user.id != self.original.user.id:
            await interaction.send("Only user who ran can respond")
            return False
        return True

    @nextcord.ui.button(label="Accept", style=nextcord.ButtonStyle.green)
    async def accept(self, _b: nextcord.ui.Button, _i: nextcord.Interaction):
        self.value = True
        self.stop()

    @nextcord.ui.button(label="Cancel", style=nextcord.ButtonStyle.red)
    async def cancel(self, _b: nextcord.ui.Button, _i: nextcord.Interaction):
        self.value = False
        self.stop()

    async def on_timeout(self):
        await self.original.edit_original_message(content="Timed out, competition not started.", view=None)


class Admin(Cog):
    def __init__(self, bot):
        self.bot = bot

        self.datetime_format = "%d/%m/%Y %H:%M"
        self.day_puzzle_releases = {
            "Monday": ["logic", "rebus"],
            "Wednesday": ["cryptic"],
            "Friday": ["minipuzz"],
        }
        # self.reminders = True

        self.name: str | None = None
        self.channel: nextcord.Channel | None = None
        self.start: date | None = None
        self.end: date | None = None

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
    @nextcord.slash_command(name="start_comp", description="Start the competition")
    # @commands.has_role(EXEC_ID)
    async def start_comp(
        self,
        interaction: nextcord.Interaction,
        name: str =nextcord.SlashOption(
            description="Just put the term the competition is running in (e.g. T3)",
        ),
        start_date: str = nextcord.SlashOption(
            description="The date of the first puzzle release. Format: DD/MM (e.g. 25/12)",
            min_length=3,
            max_length=5,
        ),
        weeks: int = nextcord.SlashOption(
            description="Number of weeks competition will run (default 10)",
            default=10,
            min_value=1,
        ),
        channel: nextcord.TextChannel = nextcord.SlashOption(
            description="Where the puzzles will be released (Default #online-puzzle-comp)",
            default=COMP_CHANNEL_ID,
            channel_types=[nextcord.ChannelType.text],
        ),
    ):
        if self.name is not None:
            await interaction.send("Only 1 comp can run at a time!")
            return

        print(self.name, self.channel, self.start)
        try:
            parsed = datetime.strptime(start_date, "%d/%m").date()
        except ValueError:
            await interaction.send("Invalid start date!")
            return

        now = datetime.now(TZ).date()
        start = parsed.replace(year=now.year)
        if start < now:
            start = start.replace(year=now.year + 1)
        
        print("Starting!", interaction, weeks, start_date, channel)

        embed = nextcord.Embed(
            title=f"Confirm start of {name} comp?",
            color=nextcord.Color.random(),
        )
        embed.add_field(name="👀 Start date", value=start.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="⏳ Duration", value=f"{weeks} weeks", inline=True)
        embed.add_field(
            name="📢 Channel",
            value=channel.mention if hasattr(channel, "mention") else f"<#{channel}>",
            inline=True)

        view = ConfirmView(interaction)

        await interaction.send(embed=embed, view=view)
        await view.wait()

        if view.value is None:
            return

        if view.value:
            await interaction.edit_original_message(view=None)

            schedule = (
                f"{len(self.day_puzzle_releases)} puzzles will be released per week:\n" +
                f"\n".join(f"**{day}:** {' or '.join(puzzles)}"
                    for day, puzzles in self.day_puzzle_releases.items()
                )
            )

            embed = nextcord.Embed(
                title=f"✅ The {name} WOPC is setup!",
                color=nextcord.Color.random(),
            )            
            embed.add_field(name="📅 Current schedule", value=schedule, inline=False)
            embed.add_field(name="🔔 Reminders", value="Reminders sent the day before release", inline=False)
            embed.set_footer(text=f"You can edit this by using /command blah blah")
            await interaction.send(embed=embed)

            self.name = name
            self.start = start
            self.end = start + timedelta(weeks=weeks)
            self.channel = channel

            # Setup tasks loop

        else:
            await interaction.edit_original_message(view=None)
            await interaction.send("❌ Setup cancelled.")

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
