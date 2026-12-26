from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.config import config
from src.views import HelpMenu

EXEC_ID = config["EXEC_ID"]

ADMIN = (
    "🧑‍💼 Admin Commands",
    ["admin start_comp", "admin end_comp", "admin comp_details", "admin add_puzzle"],
)
GROUPS = [
    ("🧩 Puzzle Commands", ["get"]),
    ("🕵️ Player Commands", ["nickname"]),
    ("📖 Leaderboard Commands", ["leaderboard"]),
    ("🤫 Submission Commands (DM bot to use)", ["submit"]),
]


class Help(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Help!")

    @app_commands.command(name="help", description="Get a list of bot commands")
    async def help(self, interaction: Interaction):
        await interaction.response.defer()

        ids = {c.name: c.id for c in await self.bot.tree.fetch_commands()}
        descriptions = {
            c.qualified_name: c.description for c in self.bot.tree.walk_commands()
        }

        def line(name: str) -> str:
            cmd_id = ids.get(name.split()[0])
            clickable = f"</{name}:{cmd_id}>" if cmd_id else f"/{name}"
            return f"{clickable} - {descriptions.get(name, '')}"

        exec = any(role.name == EXEC_ID for role in interaction.user.roles)
        groups = ([ADMIN] if exec else []) + GROUPS

        view = HelpMenu(
            [(title, "\n".join(line(n) for n in names)) for title, names in groups]
        )
        await interaction.followup.send(view=view)

    @app_commands.command(name="credits", description="Credits for the bot")
    async def credits(self, interaction: Interaction):
        title = "🙏 Thank you to those who helped!"
        credits = (
            "This bot was inspired by features from hunt bot and weekly puzzle bot by "
            "@SkellyBG, @eluric and @tlgeotau.\n"
            "Also, thank you to all testers!\n"
            "And special thanks to you for using the bot :)"
        )
        footer = (
            "-# This bot was built by @tinytimtam "
            "(github: [iLoveAlgorithms](https://github.com/iLoveAlgorithms/)) · "
            "Please dm me about issues/queries/anything!"
        )
        await interaction.response.send_message(
            view=HelpMenu([(title, credits), ("", footer)])
        )


async def setup(bot):
    await bot.add_cog(Help(bot))
