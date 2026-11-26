from nextcord.ext.commands import Cog

class Leaderboard(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Leaderboard!")


def setup(bot):
    bot.add_cog(Leaderboard(bot))