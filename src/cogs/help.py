from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.config import config
from src.views import HelpMenu

EXEC_ID = config["EXEC_ID"]


class Help(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Help!")

    @app_commands.command(name="help", description="Get a list of bot commands")
    async def help(self, interaction: Interaction):
        admin_commands = [
            "</admin start_comp> - Start a comp by setting a name and start date",
            "</admin end_comp> - End a comp",
            "</admin comp_details> - Get the admin-related details of the comp",
            "</admin add_puzzle> - Schedule a puzzle that will be scheduled and released",
        ]

        puzzle_commands = [
            "/submit",
            "/User",
        ]

        player_commands = [
            "/nickname",
        ]

        submission_commands = [
            "/submit",
        ]

        cmd_sections = [
            ("🧩 Puzzle Commands", "\n".join(puzzle_commands)),
            ("🕵️ Player Commands", "\n".join(player_commands)),
            ("🤫 Submission Commands (DM THIS BOT)", "\n".join(submission_commands)),
        ]

        if any(role.name == EXEC_ID for role in interaction.user.roles):
            cmd_sections.insert(0, ("🧑‍💼 Admin Commands", "\n".join(admin_commands)))

        await interaction.response.send_message(view=HelpMenu(cmd_sections))


async def setup(bot):
    await bot.add_cog(Help(bot))
