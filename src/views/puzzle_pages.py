from datetime import timedelta

from discord import Interaction

from src.utils.timeutil import now

from .pagination import PaginationView


class PuzzlePagesView(PaginationView):
    """Pages for all puzzles uploaded to comp. One page for each week."""

    def __init__(
        self,
        interaction: Interaction,
        puzzles,
        total_weeks: int,
        curr_week: int = 0,
        timeout=300,
    ):
        self.puzzles = puzzles
        super().__init__(
            interaction,
            "Admin Puzzle View",
            self._pages(puzzles, total_weeks),
            timeout=timeout,
        )
        if 1 <= curr_week <= total_weeks:
            self.page_num = curr_week - 1
            self.render()

    # ---------- formatting ----------
    def emoji(self, puzzle) -> str:
        if puzzle.released:
            return "✅"
        if puzzle.release_time <= now():
            return "🚨"
        if puzzle.release_time <= now() + timedelta(days=1):
            return "⚠️"
        return "📅"

    def _puzz_details(self, puzzle) -> str:
        ts = int(puzzle.release_time.timestamp())
        details = [f"Writer: {puzzle.writer}", f"Answer: {puzzle.answer}"]
        if puzzle.link:
            details.append(f"[link 📝]({puzzle.link})")
        return (
            f"**{self.emoji(puzzle)} [{puzzle.id}]({puzzle.url})** · <t:{ts}:f> (<t:{ts}:R>)\n"
            f"{' · '.join(details)}"
        )

    def _pages(self, puzzles, total_weeks) -> list[str]:
        if not puzzles:
            return ["*No puzzles added to comp!*"]

        by_week: dict[int, list] = {}
        for p in puzzles:
            by_week.setdefault(p.week, []).append(p)

        return [
            f"### Week {week}\n"
            + "\n\n".join(self._puzz_details(p) for p in by_week[week])
            if week in by_week
            else f"### No puzzles scheduled yet for Week {week}!"
            for week in range(1, total_weeks + 1)
        ]
