from glob import glob

import discord
from discord.ext import commands

from src.db.database import Database
from src.settings.settings import Settings
from src.config import config

PREFIX = '!'
intents = discord.Intents.all()

class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=PREFIX, intents=intents)
        # self.session = None
        self.db = Database()
        self.settings = Settings()

    async def setup_hook(self):
        await self.db.open()
        print("Connection with db opened!")

        cogs = [path.split("/")[-1][:-3] for path in glob("./src/cogs/*.py")]
        for cog in cogs:
            await self.load_extension(f"src.cogs.{cog}")
            print(f"Loaded {cog}")

        print(f"Loaded all cogs")

        await self.tree.sync()

    async def close(self):
        await self.db.close()
        print("Connection with db closed!")
        await super().close()

    
bot = Bot()
bot.run(config["DISCORD_TOKEN"])