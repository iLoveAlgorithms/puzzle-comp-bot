from glob import glob

import nextcord
from nextcord.ext import commands
from src.config import config

PREFIX = '!'

intents = nextcord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents)

def load_cogs():
    cogs = [path.split("/")[-1][:-3] for path in glob("./src/cogs/*.py")]
    for cog in cogs:
        bot.load_extension(f"src.cogs.{cog}")
        print(f"Loaded {cog}")

    print(f"Loaded all cogs")

@bot.event
async def on_ready():
    load_cogs()
    print("Bot is ready")

@bot.slash_command()
async def idk(interaction):
    await interaction.send("fa")

@bot.command()
async def bar(interaction):
    await interaction.send("foo")

@bot.slash_command()
async def hello(interaction):
    await interaction.send("hi")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    if "foo" in message.content:
        await message.channel.send("BAR")

    await bot.process_commands(message)

bot.run(config["DISCORD_TOKEN"])