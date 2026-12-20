import discord


class PaginationView(discord.ui.LayoutView):
    def __init__(
        self,
        interaction: discord.Interaction,
        title,
        pages,
        *rows: discord.ui.Item,
        timeout=300,
    ):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.pages = pages
        self.page_num = 0

        self.body = discord.ui.TextDisplay("")
        self.footer = discord.ui.TextDisplay("")

        self.first = self.nav_button("⏪︎", lambda p: 0)
        self.prev = self.nav_button("◀", lambda p: p - 1)
        self.next = self.nav_button("▶", lambda p: p + 1)
        self.last = self.nav_button("⏩︎", lambda p: len(self.pages) - 1)
        self.jump = self.jump_button("＃")

        self.add_item(
            discord.ui.Container(
                discord.ui.TextDisplay(f"## {title}"),
                discord.ui.Separator(),
                self.body,
                discord.ui.Separator(),
                self.footer,
                discord.ui.Separator(),
                *rows,
                discord.ui.ActionRow(
                    self.first, self.prev, self.next, self.last, self.jump
                ),
            )
        )
        self.render()

    def nav_button(self, label: str, adjPage) -> discord.ui.Button:
        button = discord.ui.Button(label=label, style=discord.ButtonStyle.secondary)

        async def callback(interaction: discord.Interaction):
            self.page_num = adjPage(self.page_num)
            await self.update(interaction)

        button.callback = callback
        return button

    def jump_button(self, label: str) -> discord.ui.Button:
        button = discord.ui.Button(label=label, style=discord.ButtonStyle.secondary)

        async def callback(interaction: discord.Interaction):
            numInput = discord.ui.TextInput(max_length=2)
            modal = discord.ui.Modal(title="Jump to page")
            modal.add_item(
                discord.ui.Label(text=f"Page (1-{len(self.pages)})", component=numInput)
            )

            async def on_submit(mi: discord.Interaction):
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

    async def update(self, interaction: discord.Interaction):
        self.render()
        await interaction.response.edit_message(view=self)

    async def on_timeout(self):
        for item in self.walk_children():
            if isinstance(item, (discord.ui.Button, discord.ui.Select)):
                item.disabled = True
        try:
            await self.interaction.edit_original_response(view=self)
        except discord.HTTPException:
            pass
