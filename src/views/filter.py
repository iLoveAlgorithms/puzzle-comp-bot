from datetime import timedelta

import discord

from src.utils.timeutil import now

from .pagination import PaginationView

ALL = "__all__"
WEEKS_PER_PAGE = 2


class PuzzleFilterView(PaginationView):
    def __init__(
        self, interaction: discord.Interaction, puzzles, curr_week: int = 0, timeout=300
    ):
        self.puzzles = puzzles
        # self.week = ALL
        # self.type = ALL
        # self.weeks = sorted({p.week for p in puzzles})
        # self.types = sorted({p.type for p in puzzles})

        super().__init__(
            interaction, "Admin Puzzle View", self._pages(puzzles), timeout=timeout
        )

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
        details = [f"Writer: {puzzle.author}", f"Answer: {puzzle.answer}"]
        if puzzle.link:
            details.append(f"[link 📝]({puzzle.link})")
        return (
            f"**{self.emoji(puzzle)} [{puzzle.puzzle_id}]({puzzle.image_url})** · <t:{ts}:f> (<t:{ts}:R>)\n"
            f"{' · '.join(details)}"
        )

    def _pages(self, puzzles) -> list[str]:
        if not puzzles:
            return ["*No puzzles added to comp!*"]

        by_week: dict[int, list] = {}
        for p in puzzles:
            by_week.setdefault(p.week, []).append(p)

        blocks = [
            f"### Week {week}\n" + "\n\n".join(self._puzz_details(p) for p in group)
            for week, group in sorted(by_week.items())
        ]

        return [
            "\n".join(blocks[i : i + WEEKS_PER_PAGE])
            for i in range(0, len(blocks), WEEKS_PER_PAGE)
        ]

    # def update_widget(self):
    #     super().update_widget()
    #     self.week_select.options = self.options(self.weeks, self.week)
    #     self.type_select.options = self.options(self.types, self.type)

    # def options(self, items, selected):
    #     opts = [discord.SelectOption(label="All", value=ALL)]
    #     for item in items[: MAX_OPTIONS - 1]:
    #         opts.append(
    #             discord.SelectOption(
    #                 label=str(item),
    #                 value=str(item),
    #                 default=(selected == str(item)),
    #             )
    #         )
    #     return opts

    # def filtered(self):
    #     return [
    #         p
    #         for p in self.puzzles
    #         if (self.week == ALL or str(p.week) == self.week)
    #         and (self.type == ALL or str(p.type) == self.type)
    #     ]

    # async def apply_filters(self, interaction):
    #     self.pages = self.build_pages(self.filtered())
    #     self.page_num = 0
    #     await self.update_page(interaction)

    # # FIX AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
    # def release_emoji(self, puzz):
    #     now_dt = now()
    #     if puzz.release_time <= now_dt:
    #         return ":white_check_mark:" if puzz.released else ":rotating_light:"
    #     if puzz.release_time <= now_dt + timedelta(days=1):
    #         return ":warning:"
    #     return ":alarm_clock:"

    # def build_pages(self, puzzles):
    #     if not puzzles:
    #         return [
    #             discord.Embed(
    #                 title="All Puzzles!",
    #                 description="No puzzles match these filters",
    #                 color=discord.Color.random(),
    #             )
    #         ]

    #     num_pages = (len(puzzles) + PUZZLES_PER_PAGE - 1) // PUZZLES_PER_PAGE
    #     pages = []
    #     for page_num in range(num_pages):
    #         start = page_num * PUZZLES_PER_PAGE
    #         ids, answers, times = [], [], []

    #         for puzz in puzzles[start : start + PUZZLES_PER_PAGE]:
    #             if puzz.link:
    #                 ids.append(
    #                     f"[{puzz.puzzle_id}]({puzz.image_url}) by {puzz.author}"
    #                     # FIX AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
    #                     f" - [link 📝]({puzz.link})"
    #                 )
    #             else:
    #                 ids.append(f"[{puzz.puzzle_id}]({puzz.image_url}) by {puzz.author}")
    #             answers.append(puzz.answer)

    #             times.append(
    #                 f"{self.release_emoji(puzz)} <t:{int(puzz.release_time.timestamp())}:f>"
    #             )

    #         embed = discord.Embed(
    #             title="Puzzles", description="All puzzles", color=discord.Color.random()
    #         )
    #         embed.add_field(name="Puzzle", value="\n".join(ids))
    #         embed.add_field(name="Answer", value="\n".join(answers))
    #         embed.add_field(name="Release time", value="\n".join(times))
    #         embed.set_footer(text=f"Page {page_num + 1} of {num_pages}")
    #         pages.append(embed)

    #     return pages

    # @discord.ui.select(placeholder="Filter by week", row=0)
    # async def week_select(
    #     self, interaction: discord.Interaction, select: discord.ui.Select
    # ):
    #     self.week = select.values[0]
    #     await self.apply_filters(interaction)

    # @discord.ui.select(placeholder="Filter by puzzle type", row=1)
    # async def type_select(
    #     self, interaction: discord.Interaction, select: discord.ui.Select
    # ):
    #     self.type = select.values[0]
    #     await self.apply_filters(interaction)
