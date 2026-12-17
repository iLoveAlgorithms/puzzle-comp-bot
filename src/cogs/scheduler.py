import traceback

from nextcord.ext import tasks
from nextcord.ext.commands import Cog

from src.settings.settings import Settings
from src.repos.puzzle import PuzzleRepo


class Scheduler(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = bot.settings
        self.puzzles = PuzzleRepo(bot.db)

    @Cog.listener()
    async def on_ready(self):
        print("Scheduler ready!!")

        if not self.release_puzzles.is_running():
            self.release_puzzles.start()

    def cog_unload(self):
        self.release_puzzles.cancel()

    # ---------- Release puzzles ----------
    @tasks.loop(minutes=1)
    async def release_puzzles(self):
        try:    
            if not self.settings.is_setup:
                return
            channel = self.bot.get_channel(int(self.settings.channel_id))
            if channel is None:
                return
            for puzzle in await self.puzzles.get_scheduled():
                if not puzzle.puzzle_id.startswith(f"W{self.settings.week()}_"):
                    continue

                msg = (
                    f"## NO SPOILERS PLEASE\n"
                    f"Submit your answer by dming bot with "
                    f"\"guess {puzzle.puzzle_id} " "{youranswer}" f"\"\n"
                    f"You can ask for hints once top 5's taken;\n"
                    f"there'll be a message letting you know when!\n"
                    f"TODO: POINTS SYSTEM\n"
                    f"-----\n"
                    f"{puzzle.image_url}"
                )

                await channel.send(msg)
                await self.puzzles.mark_released(puzzle.puzzle_id)
        except Exception:
            traceback.print_exc()

    @release_puzzles.before_loop
    async def before_release_puzzles(self):
        await self.bot.wait_until_ready()

    # ---------- reminders (todo) ----------
    # @tasks.loop(time=time(hour=17, minute=0, tzinfo=TZ))
    # async def reminder(self):
    #     today = datetime.now(TZ).date()
    #     tag = make_tag_from_date_week_yr_etc.
    #     puzzles = get_puzzle()
    
    # @daily_reminder.before_loop
    # async def before_daily_reminder(self):
    #     await self.bot.wait_until_ready()

def setup(bot):
    bot.add_cog(Scheduler(bot))
