from nextcord.ext.commands import Cog

class Puzzles(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Puzzles!")


def setup(bot):
    bot.add_cog(Puzzles(bot))