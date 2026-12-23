from datetime import datetime

from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.utils.timeutil import DATE_FORMAT, now
from src.views import (
    CompConfirm,
    CompDetails,
    TextConfirm,
)


@app_commands.default_permissions(manage_guild=True)
@app_commands.guild_only()
class AdminComp(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.comp = bot.comp

    @Cog.listener()
    async def on_ready(self):
        print("Admin comp ready!")

    # ---------- start comp ----------
    @app_commands.command(name="start_comp", description="Start a competition")
    @app_commands.describe(
        name="Just put the term the competition is running in (e.g. T3)",
        start_date="Date of the first puzzle release. Must be a Monday. Format: DD/MM (e.g. 25/12)",
    )
    # @commands.has_role(EXEC_ID)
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

        if not await CompConfirm(interaction, self.comp, name, start).prompt():
            return

        # Check that a different comp hadn't just begun
        if not self.comp.start(name, start):
            await interaction.followup.send(
                content="Not started since different comp has begun!"
            )
            return

        await interaction.followup.send(
            f"## ✅ {name} WOPC is setup!\n"
            f"**Status: {self.comp.status_text}\n"
            "Make sure to add puzzles!**"
        )
        # TODO Setup tasks loop

    # ---------- end comp ----------
    @app_commands.command(name="end_comp", description="End a running comp")
    # @commands.has_role(EXEC_ID)
    async def end_comp(self, interaction: Interaction):
        if not self.comp.is_setup:
            await interaction.response.send_message("No comp to end!", ephemeral=True)
            return
        # self.schedule_reminder(None)
        if not await TextConfirm(
            interaction,
            "Are you sure you want to end comp?\n"
            f"**Status: {self.comp.status_text}**\n",
        ).prompt():
            return
        self.comp.end()
        await interaction.followup.send("Comp ended.")

    # ---------- comp details ----------
    @app_commands.command(name="comp_details", description="Get comp details")
    # @commands.has_role(EXEC_ID)
    async def comp_details(self, interaction: Interaction):
        if not self.comp.is_setup:
            await interaction.response.send_message(
                "No comp running right now!", ephemeral=True
            )
            return
        await interaction.response.send_message(view=CompDetails(self.comp))

    # TODO: MAKE COMMANDS TO EDIT SETTINGS
    # IN THAT MODAL, ALSO SUPPORT MORE PUZZLE TYPES AND SCHEDULES


async def setup(bot):
    await bot.add_cog(AdminComp(bot))
