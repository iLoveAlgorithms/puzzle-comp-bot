from nextcord.ext.commands import Cog

class Profile(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Profile!")


def setup(bot):
    bot.add_cog(Profile(bot))