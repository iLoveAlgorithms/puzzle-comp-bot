from glob import glob

import nextcord
from nextcord.ext import commands

from src.db.database import Database
from src.config import config

PREFIX = '!'
intents = nextcord.Intents.all()

class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=PREFIX, intents=intents)
        self.session = None
        self.db = Database()
        self._db_ready = False
        self.load_cogs()

    def load_cogs(self):
        cogs = [path.split("/")[-1][:-3] for path in glob("./src/cogs/*.py")]
        for cog in cogs:
            self.load_extension(f"src.cogs.{cog}")
            print(f"Loaded {cog}")

        print(f"Loaded all cogs")

    async def on_ready(self):
        if not self._db_ready:
            await self.db.open()
            self._db_ready = True
            print("Connection with db opened!")


    async def close(self):
        await self.db.close()
        await super().close()

    
bot = Bot()
bot.run(config["DISCORD_TOKEN"])