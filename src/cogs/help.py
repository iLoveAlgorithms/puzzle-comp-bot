from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.config import config
from src.views import HelpMenu

EXEC_ID = config["EXEC_ID"]

ADMIN = ["admin start_comp", "admin end_comp", "admin comp_details", "admin add_puzzle"]
PUZZLE = ["get"]
PLAYER = ["nickname"]
LEADERBOARD = ["leaderboard"]
SUBMISSION = ["submit"]


@app_commands.guild_only()
class Help(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Help!")

    async def _line(self, name, ids, descriptions):
        cmd_id = ids.get(name.split()[0])
        clickable = f"</{name}:{cmd_id}>" if cmd_id else f"/{name}"
        return f"{clickable} - {descriptions.get(name, '')}"

    @app_commands.command(name="help", description="Get a list of bot commands")
    async def help(self, interaction: Interaction):
        await interaction.response.defer()

        ids = {c.name: c.id for c in await self.bot.tree.fetch_commands()}
        descriptions = {
            c.qualified_name: c.description for c in self.bot.tree.walk_commands()
        }

        groups = [
            (
                "🧩 Puzzle Commands",
                [await self._line(n, ids, descriptions) for n in PUZZLE],
            ),
            (
                "🕵️ Player Commands",
                [await self._line(n, ids, descriptions) for n in PLAYER],
            ),
            (
                "📖 Leaderboard Commands",
                [await self._line(n, ids, descriptions) for n in LEADERBOARD],
            ),
            (
                "🤫 Submission Commands (DM THIS BOT)",
                [await self._line(n, ids, descriptions) for n in SUBMISSION],
            ),
        ]

        if any(role.name == EXEC_ID for role in interaction.user.roles):
            groups.insert(
                0,
                (
                    "🧑‍💼 Admin Commands",
                    [await self._line(n, ids, descriptions) for n in ADMIN],
                ),
            )

        view = HelpMenu([(title, "\n".join(lines)) for title, lines in groups])
        await interaction.followup.send(view=view)


async def setup(bot):
    await bot.add_cog(Help(bot))
