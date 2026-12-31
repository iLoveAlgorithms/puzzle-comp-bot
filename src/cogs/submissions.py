from discord import Interaction, app_commands
from discord.ext.commands import Cog

from src.repos import PlayerRepo, PuzzleRepo, SubmissionRepo
from src.utils.autocomplete import type_autocomplete
from src.utils.timeutil import now


@app_commands.dm_only()
class Submissions(Cog):
    def __init__(self, bot):
        self.bot = bot
        self.comp = bot.comp
        self.players = PlayerRepo(bot.db)
        self.puzzles = PuzzleRepo(bot.db)
        self.submissions = SubmissionRepo(bot.db)

    @Cog.listener()
    async def on_ready(self):
        print("Submissions!")

    @app_commands.command(
        name="submit", description="Guess the answer to a puzzle from this week."
    )
    @app_commands.describe(
        guess="Your guess to the puzzle",
        type="The type of the puzzle. Default: Most recent puzzle",
    )
    @app_commands.autocomplete(type=type_autocomplete)
    async def submit_guess(
        self,
        interaction: Interaction,
        guess: str,
        # week: app_commands.Range[int, 1, 52] | None = None,
        type: str | None = None,
    ):
        await interaction.response.defer()

        player = await self.players.get_player(interaction.user.id)
        if not player:
            await interaction.followup.send(
                "A catastrophic error has occured. Please try again"
            )
            return
        if type is None:
            puzzle = await self.puzzles.get_most_recent_puzzle()
        else:
            puzzle = await self.puzzles.get_puzzle(
                puzzle_id=f"W{self.comp.week()}_{type}"
            )

        if puzzle is None or not puzzle.released or puzzle.week != self.comp.week():
            await interaction.followup.send("No available puzzle to submit to!")
            return

        accepted = puzzle.answer == guess.lower()

        await self.submissions.create_submission(
            player.id, puzzle.id, guess, accepted, now()
        )

        if not accepted:
            await interaction.followup.send("Your submission is incorrect! Try again!")
            return

        correct_submissions = self.submissions.get_correct_submissions(puzzle.id)
        if any(submission.player_id == player.id for submission in correct_submissions):
            await interaction.followup.send("You have already completed this puzzle!")
            return

        await interaction.followup.send("Your submission is ...CORRECT!")


async def setup(bot):
    await bot.add_cog(Submissions(bot))
