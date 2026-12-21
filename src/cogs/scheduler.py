import traceback
from datetime import datetime, time

from discord.ext import tasks
from discord.ext.commands import Cog

from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import DAYS, TZ, now


class Scheduler(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings = bot.settings
        self.puzzles = PuzzleRepo(bot.db)

    async def cog_load(self):
        self.release_puzzles.start()
        self.settings.subscribe(self.schedule_reminder)
        self.schedule_reminder()

    def cog_unload(self):
        self.release_puzzles.cancel()
        self.settings.unsubscribe(self.schedule_reminder)

    def release_message(self, puzzle):
        return (
            f"## WEEK {puzzle.week} {puzzle.type}\n"
            "**NO SPOILERS PLEASE**\n"
            f'Submit your answer by dming bot "guess {puzzle.id} {{youranswer}}"\n'
            "You can ask for hints once top 5 has been taken - you will be notified!\n"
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
                if not puzzle.id.startswith(f"W{self.settings.week()}_"):
                    continue

                msg = self.release_message(puzzle)

                await channel.send(msg)
                await channel.send(puzzle.url)
                await self.puzzles.mark_released(puzzle.id)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    @release_puzzles.before_loop
    async def before_release_puzzles(self):
        await self.bot.wait_until_ready()

    # ---------- reminders ----------
    def schedule_reminder(self):
        s = self.settings
        if not s.is_setup or not s.reminder:
            self.send_reminder.cancel()
            return
        fire_time = (datetime.combine(now().date(), s.release_time) - s.reminder).time()
        self.send_reminder.change_interval(time=fire_time.replace(tzinfo=TZ))
        if self.send_reminder.is_running():
            self.send_reminder.restart()
        else:
            self.send_reminder.start()

    @tasks.loop(time=time(hour=17, tzinfo=TZ))
    async def send_reminder(self):
        try:
            s = self.settings
            if not s.is_setup:  # Safety net
                return
            channel = self.bot.get_channel(int(self.settings.reminder_channel))
            if channel is None or s.reminder is None:
                return

            due = now() + s.reminder
            week = s.week(due.date())
            options = s.schedule[DAYS[due.weekday()]]
            if not options or not 1 <= week <= s.weeks:
                return

            for type in options:
                if await self.puzzles.get_puzzle(f"W{week}_{type}"):
                    return

            await channel.send(
                f"Week {week}'s {DAYS[due.weekday()]} puzzle releases in {s.reminder.total_seconds() // 3600} hours!\n"
                "Use /add_puzzle to add the puzzle!"
            )
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    @send_reminder.before_loop
    async def before_send_reminder(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Scheduler(bot))
