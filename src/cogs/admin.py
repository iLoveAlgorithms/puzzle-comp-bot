from nextcord.ext.commands import Cog

class Admin(Cog):
    def __init__(self, bot):
        self.bot = bot

    @Cog.listener()
    async def on_ready(self):
        print("Admin!")


def setup(bot):
    bot.add_cog(Admin(bot))