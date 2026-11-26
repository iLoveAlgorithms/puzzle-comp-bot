from nextcord.ext.commands import Cog

class Help(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Help!")


def setup(bot):
    bot.add_cog(Help(bot))