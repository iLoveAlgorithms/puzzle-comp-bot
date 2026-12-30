import discord
from discord import Colour, Interaction, ui


class PaginationView(ui.LayoutView):
    """Paged text with navigation buttons, including a jump button."""

    def __init__(
        self,
        interaction: Interaction,
        title,
        pages,
        *rows: ui.Item,
        timeout=300,
    ):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.pages = pages
        self.page_num = 0

        self.body = ui.TextDisplay("")
        self.footer = ui.TextDisplay("")

        self.first = self.nav_button("⏪︎", lambda p: 0)
        self.prev = self.nav_button("◀", lambda p: p - 1)
        self.next = self.nav_button("▶", lambda p: p + 1)
        self.last = self.nav_button("⏩︎", lambda p: len(self.pages) - 1)
        self.jump = self.jump_button("#")

        self.add_item(
            ui.Container(
                ui.TextDisplay(f"## {title}"),
                ui.Separator(),
                self.body,
                ui.Separator(),
                self.footer,
                ui.Separator(),
                *rows,
                ui.ActionRow(self.first, self.prev, self.next, self.last, self.jump),
                accent_colour=Colour.random(),
            )
        )
        self.render()

    def nav_button(self, label: str, adjPage) -> ui.Button:
        button = ui.Button(label=label, style=discord.ButtonStyle.secondary)

        async def callback(interaction: Interaction):
            self.page_num = adjPage(self.page_num)
            await self.update(interaction)

        button.callback = callback
        return button

    def jump_button(self, label: str) -> ui.Button:
        button = ui.Button(label=label, style=discord.ButtonStyle.secondary)

        async def callback(interaction: Interaction):
            numInput = ui.TextInput(max_length=2)
            modal = ui.Modal(title="Jump to page")
            modal.add_item(
                ui.Label(text=f"Page (1-{len(self.pages)})", component=numInput)
            )

            async def on_submit(mi: Interaction):
                if numInput.value.strip().isdigit():
                    self.page_num = int(numInput.value) - 1
                await self.update(mi)

            modal.on_submit = on_submit
            await interaction.response.send_modal(modal)

        button.callback = callback
        return button

    def render(self):
        last_page = len(self.pages) - 1
        self.page_num = min(self.page_num, last_page)
        self.page_num = max(self.page_num, 0)

        self.body.content = self.pages[self.page_num]
        self.footer.content = f" - Page {self.page_num + 1} of {last_page + 1}"

        self.first.disabled = self.prev.disabled = self.page_num == 0
        self.last.disabled = self.next.disabled = self.page_num == last_page

    async def update(self, interaction: Interaction):
        self.render()
        await interaction.response.edit_message(view=self)

    async def on_timeout(self):
        for item in self.walk_children():
            if isinstance(item, (ui.Button, ui.Select)):
                item.disabled = True
        try:
            await self.interaction.edit_original_response(view=self)
        except discord.HTTPException:
            pass
