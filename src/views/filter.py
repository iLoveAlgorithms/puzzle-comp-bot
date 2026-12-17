import nextcord

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .pagination import PaginationView

ALL = "__all__"
MAX_OPTIONS = 25
PUZZLES_PER_PAGE = 10
TZ = ZoneInfo("Australia/Sydney")

class ListFilterView(PaginationView):
    def __init__(self, puzzles):
        self.puzzles = puzzles
        self.week = ALL
        self.type = ALL
        self.weeks = sorted({p.week for p in puzzles})
        self.types = sorted({p.type for p in puzzles})

        super().__init__(self.build_pages(puzzles))

    def filtered(self):
        return [
            p for p in self.puzzles
            if (self.week == ALL or str(p.week) == self.week)
            and (self.type == ALL or str(p.type) == self.type)
        ]

    def options(self, items, selected):
        opts = [nextcord.SelectOption(label="All", value=ALL, default=(selected == ALL))]
        for item in items[:MAX_OPTIONS - 1]:
            opts.append(
                nextcord.SelectOption(
                    label=str(item),
                    value=str(item),
                    default=(selected == str(item)),
                )

            )
        return opts

    def update_widget(self):
        super().update_widget()
        self.week_select.options = self.options(self.weeks, self.week)
        self.type_select.options = self.options(self.types, self.type)


    async def apply_filters(self, interaction):
        self.pages = self.build_pages(self.filtered())
        self.page_num = 0
        await self.refresh(interaction)

    
    def release_emoji(self, puzz):
        now = datetime.now(TZ)
        if puzz.release_time < now:
            return ":white_check_mark:" if puzz.released else ":rotating_light:"
        if puzz.release_time < now + timedelta(days=1):
            return ":warning:"
        return ":alarm_clock:"

    def build_pages(self, puzzles):
        if not puzzles:
            return [nextcord.Embed(
                title="All Puzzles!",
                description="No puzzles match these filters",
                color=nextcord.Color.random(),
            )]

        num_pages = (len(puzzles) + PUZZLES_PER_PAGE - 1) // PUZZLES_PER_PAGE
        pages = []

        for page_num in range(num_pages):
            start = page_num * PUZZLES_PER_PAGE
            ids, answers, times = [], [], []

            for puzz in puzzles[start:start + PUZZLES_PER_PAGE]:
                if puzz.link:
                    ids.append(f"[{puzz.puzzle_id}]({puzz.image_url}) by {puzz.author}"
                    f" - [link :pencil:]({puzz.link})")
                else:
                    ids.append(f"[{puzz.puzzle_id}]({puzz.image_url}) by {puzz.author}")
                answers.append(puzz.answer)

                times.append(f"{self.release_emoji(puzz)} <t:{int(puzz.release_time.timestamp())}:f>")
        
            embed = nextcord.Embed(
                title="Puzzles",
                description="All puzzles",
                color=nextcord.Color.random()
            )
            embed.add_field(name="Puzzle", value="\n".join(ids))
            embed.add_field(name="Answer", value="\n".join(answers))
            embed.add_field(name="Release time", value="\n".join(times))
            embed.set_footer(text=f"Page {page_num + 1} of {num_pages}")
            pages.append(embed)

        return pages

    @nextcord.ui.string_select(placeholder="Filter by week", custom_id="week")
    async def week_select(self, select: nextcord.ui.StringSelect, interaction: nextcord.Interaction):
        self.week = select.values[0]
        await self.apply_filters(interaction)

    @nextcord.ui.string_select(placeholder="Filter by puzzle type", custom_id="type")
    async def type_select(self, select: nextcord.ui.StringSelect, interaction: nextcord.Interaction):
        self.type = select.values[0]
        await self.apply_filters(interaction)