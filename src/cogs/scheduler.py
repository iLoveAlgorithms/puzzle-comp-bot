import traceback
from datetime import datetime, time

from discord.ext import tasks
from discord.ext.commands import Cog

from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import DAYS, TZ, now


class Scheduler(Cog):
    """All tasks that run on a timed loop."""

    def __init__(self, bot):
        self.bot = bot
        self.comp = bot.comp
        self.puzzles = PuzzleRepo(bot.db)

    async def cog_load(self):
        self.release_puzzles.start()
        self.comp.subscribe(self.schedule_reminder)
        self.schedule_reminder()

    def cog_unload(self):
        self.release_puzzles.cancel()
        self.comp.unsubscribe(self.schedule_reminder)

    # ---------- Release puzzles ----------
    @tasks.loop(minutes=1)
    async def release_puzzles(self):
        """Posts puzzles for the current week that are due for release.

        Polls the DB to get the puzzles whose release_time has passed. No per-puzzle
        timers so that reschedules and restart don't need bookkeeping.
        The DB is the source of truth, so overdue puzzles get released upon restart.
        """
        try:
            if not self.comp.is_setup:
                return
            channel = self.bot.get_channel(int(self.comp.channel_id))
            if channel is None:
                return
            for puzzle in await self.puzzles.get_releases():
                if puzzle.week != self.comp.week():  # Only release current week puzzles
                    continue

                await channel.send(self.comp.release_message(puzzle))
                await channel.send(puzzle.url)
                await self.puzzles.mark_released(puzzle.id)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    @release_puzzles.before_loop
    async def before_release_puzzles(self):
        await self.bot.wait_until_ready()

    # ---------- reminders ----------
    def schedule_reminder(self):
        """Matches the reminder loop to the comp config. Runs on every comp update."""
        c = self.comp
        if not c.is_setup or not c.reminder:
            self.send_reminder.cancel()
            return
        fire_time = (datetime.combine(now().date(), c.release_time) - c.reminder).time()
        self.send_reminder.change_interval(time=fire_time.replace(tzinfo=TZ))
        if self.send_reminder.is_running():
            self.send_reminder.restart()
        else:
            self.send_reminder.start()

    @tasks.loop(time=time(hour=17, tzinfo=TZ))  # Placeholder, replaced on load
    async def send_reminder(self):
        """Reminds execs if the upcoming puzzle release has not yet been uploaded."""
        try:
            c = self.comp
            if not c.is_setup:  # Safety net
                return
            channel = self.bot.get_channel(int(self.comp.reminder_channel))
            if channel is None or c.reminder is None:
                return

            due = now() + c.reminder  # The time the puzzle is meant to release
            week = c.week(due.date())
            options = c.schedule[DAYS[due.weekday()]]
            if not options or not 1 <= week <= c.weeks:
                return

            for type in options:
                if await self.puzzles.get_puzzle(f"W{week}_{type}"):
                    return

            await channel.send(self.comp.reminder_message(due))
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    @send_reminder.before_loop
    async def before_send_reminder(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Scheduler(bot))
