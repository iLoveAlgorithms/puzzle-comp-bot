import nextcord

class PaginationView(nextcord.ui.View):
    def __init__(self, pages):
        super().__init__()

        self.page_num = 0
        self.pages = pages
        self.update_widget()

    def update_widget(self):
        self.prev.disabled = self.page_num == 0
        self.next.disabled = self.page_num == len(self.pages) - 1

    async def update_page(self, interaction: nextcord.Interaction):
        self.update_widget()
        await interaction.response.edit_message(
            embed=self.pages[self.page_num], view=self
        )

    @nextcord.ui.button(label="<", style=nextcord.ButtonStyle.secondary)
    async def prev(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.page_num -= 1
        await self.update_page(interaction)

    @nextcord.ui.button(label=">", style=nextcord.ButtonStyle.secondary)
    async def next(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.page_num += 1
        await self.update_page(interaction)

