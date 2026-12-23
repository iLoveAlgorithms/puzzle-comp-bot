from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.repos.puzzle import PuzzleRepo
from src.utils.timeutil import now, time_error
from src.views import (
    MessageConfirm,
    PuzzlePagesView,
    RescheduleConfirm,
    RescheduleModal,
)


@app_commands.default_permissions(manage_guild=True)
@app_commands.guild_only()
class AdminPuzzle(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.comp = bot.comp
        self.puzzles = PuzzleRepo(bot.db)

    @Cog.listener()
    async def on_ready(self):
        print("Admin puzzle ready!")

    # ---------- add puzzle ----------
    @app_commands.command(name="add_puzzle", description="Add puzzle to comp")
    @app_commands.describe(
        week="The week this puzzle is scheduled for",
        type="The type of the puzzle",
        image="URL to the image of the puzzle",
        answer="The answer to the puzzle",
        writer="Writer of the puzzle",
        link="Optional link to an interactive version",
    )
    # @commands.has_role(EXEC_ID)
    async def add_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
        image: str,
        answer: str,
        writer: str,
        link: str | None = None,
    ):
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        release_time = self.comp.release_datetime(week, type)
        if release_time is None:
            await interaction.response.send_message(
                f"Unknown puzzle type! Valid types: {', '.join(self.comp.puzzle_types)}",
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is not None:
            await interaction.followup.send(
                f"Puzzle for Week {week} {type} already exists!"
            )
            return

        if release_time <= now():
            confirm = RescheduleConfirm(
                interaction, "⚠️ The release time has passed!", "Proceed?", now()
            )
            if not await confirm.prompt():
                return
            release_time = max(confirm.value, now())

        await self.puzzles.add_puzzle(
            puzzle_id, image, answer, writer, link, release_time
        )

        await interaction.followup.send(
            f"Puzzle created! The ID for this puzzle is {puzzle_id}\n"
            f"Puzzle will release on <t:{int(release_time.timestamp())}:F>"
        )

    # ---------- delete puzzle ----------
    @app_commands.command(
        name="delete_puzzle", description="Delete future puzzle from comp"
    )
    @app_commands.describe(
        week="The week the puzzle is scheduled for", type="The type of the puzzle"
    )
    # @commands.has_role(EXEC_ID)
    async def delete_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        await interaction.response.defer()
        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.followup.send(f"No puzzle exists for {puzzle_id}!")
            return
        if puzzle.released:
            await interaction.followup.send(
                "Cannot delete puzzle that has been released!"
            )
            return

        await self.puzzles.delete_puzzle(puzzle_id)
        await interaction.followup.send(f"Puzzle {puzzle_id} deleted!\n")

    # ---------- list puzzle ----------
    @app_commands.command(name="list_puzzles", description="Lists all puzzles in comp")
    async def list_puzzles(self, interaction: Interaction):
        await interaction.response.defer()

        puzzles = await self.puzzles.get_puzzles()
        if not puzzles:
            await interaction.followup.send("No puzzles available!")
            return

        await interaction.followup.send(
            view=PuzzlePagesView(
                interaction, puzzles, self.comp.weeks, self.comp.week()
            )
        )

    # ---------- reschedule puzzle ----------
    @app_commands.command(
        name="reschedule_puzzle", description="Reschedules a puzzle release"
    )
    @app_commands.describe(
        week="The week of the puzzle needing rescheduling",
        type="The type of the puzzle needing rescheduling",
    )
    async def reschedule_puzzle(
        self,
        interaction: Interaction,
        week: app_commands.Range[int, 1, 52],
        type: str,
    ):
        if error := self.comp.week_error(week):
            await interaction.response.send_message(error, ephemeral=True)
            return

        puzzle_id = f"W{week}_{type}"
        puzzle = await self.puzzles.get_puzzle(puzzle_id)
        if puzzle is None:
            await interaction.response.send_message(
                f"No puzzle exists for {puzzle_id}!", ephemeral=True
            )
            return
        if puzzle.released:
            await interaction.response.send_message(
                "Cannot reschedule puzzle that has been released!", ephemeral=True
            )
            return

        modal = RescheduleModal(puzzle.release_time)
        await interaction.response.send_modal(modal)
        await modal.wait()
        if modal.value is None:
            return

        mi = modal.interaction
        new_dt = modal.value
        if error := time_error(new_dt, puzzle.release_time):
            await mi.response.send_message(error, ephemeral=True)
            return

        await mi.response.defer()
        await self.puzzles.update_release(puzzle_id, new_dt)
        ts = int(new_dt.timestamp())
        await mi.followup.send(
            f"Successfully changed release time of {puzzle_id} to <t:{ts}:F>!"
        )

        default = f"Week {week}'s {type} will now release at <t:{ts}:F> because of..."
        notice = MessageConfirm(mi, "Notify competitors?", default)
        if not await notice.prompt():
            return

        channel = self.bot.get_channel(int(self.comp.channel_id))
        if channel is None:
            await mi.followup.send(content="Couldn't find announcement channel!")
            return
        await channel.send(notice.text)
        await mi.followup.send(content="Notice of reschedule sent!")

    # ---------- autocomplete ----------
    async def type_autocomplete(
        self, _i: Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        return [
            app_commands.Choice(name=t, value=t)
            for t in self.comp.puzzle_types
            if current.lower() in t.lower()
        ][:25]

    add_puzzle.autocomplete("type")(type_autocomplete)
    delete_puzzle.autocomplete("type")(type_autocomplete)
    reschedule_puzzle.autocomplete("type")(type_autocomplete)


async def setup(bot):
    await bot.add_cog(AdminPuzzle(bot))
