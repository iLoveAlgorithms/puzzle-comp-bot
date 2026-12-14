from glob import glob

import nextcord
from nextcord.ext import commands

from src.db.database import Database
from src.helpers.settings import Settings
from src.helpers.config import config

PREFIX = '!'
intents = nextcord.Intents.all()

class Bot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=PREFIX, intents=intents)
        # self.session = None
        self.db = Database()
        self.settings = Settings()
        self.load_cogs()

    def load_cogs(self):
        cogs = [path.split("/")[-1][:-3] for path in glob("./src/cogs/*.py")]
        for cog in cogs:
            self.load_extension(f"src.cogs.{cog}")
            print(f"Loaded {cog}")

        print(f"Loaded all cogs")

    async def start(self, *args, **kwargs):
        await self.db.open()
        print("Connection with db opened!")
        await super().start(*args, **kwargs)

    async def close(self):
        await self.db.close()
        print("Connection with db closed!")
        await super().close()

    
bot = Bot()
bot.run(config["DISCORD_TOKEN"])