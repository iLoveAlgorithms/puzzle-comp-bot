from nextcord.ext.commands import Cog

class Submissions(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Submissions!")


def setup(bot):
    bot.add_cog(Submissions(bot))