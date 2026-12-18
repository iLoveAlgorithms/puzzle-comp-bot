import traceback

from discord.ext import tasks
from discord.ext.commands import Cog

from datetime import datetime, time
from zoneinfo import ZoneInfo

from src.settings.settings import Settings
from src.repos.puzzle import PuzzleRepo

TZ = ZoneInfo("Australia/Sydney")

class Scheduler(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = bot.settings
        self.puzzles = PuzzleRepo(bot.db)

    async def cog_load(self):
        self.release_puzzles.start()

    def cog_unload(self):
        self.release_puzzles.cancel()

    def release_message(self, puzzle):
        return (
            f"## WEEK {puzzle.week} {puzzle.type}\n"
            "**NO SPOILERS PLEASE**\n"
            f'Submit your answer by dming bot "guess {puzzle.puzzle_id} {{youranswer}}"\n'
            "You can ask for hints once top 5's taken;\n"
            "there'll be a message letting you know when!\n"
            "TODO: POINTS SYSTEM\n"
            "-----\n"
        )

    # ---------- Release puzzles ----------
    @tasks.loop(minutes=1)
    async def release_puzzles(self):
        try:    
            if not self.settings.is_setup:
                return
            channel = self.bot.get_channel(int(self.settings.channel_id))
            if channel is None:
                return
            for puzzle in await self.puzzles.get_releases():
                if not puzzle.puzzle_id.startswith(f"W{self.settings.week()}_"):
                    continue

                msg = self.release_message(puzzle)

                await channel.send(msg)
                await channel.send(puzzle.image_url)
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
    #     # tag = make_tag_from_date_week_yr_etc.
    #     # puzzles = get_puzzle()
    
    # @reminder.before_loop
    # async def before_daily_reminder(self):
    #     await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Scheduler(bot))
