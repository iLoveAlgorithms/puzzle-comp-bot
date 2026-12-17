import nextcord

class PaginationView(nextcord.ui.View):
    def __init__(self, pages):
        super().__init__()

        self.page_num = 0
        self.pages = pages
        self.prev.disabled = True
        self.next.disabled = self.page_num == len(self.pages) - 1

    async def change_page(self, interaction: nextcord.Interaction):
        self.prev.disabled = self.page_num == 0
        self.next.disabled = self.page_num == len(self.pages) - 1
        await interaction.response.edit_message(
            embed=self.pages[self.page_num], view=self
        )

    @nextcord.ui.button(label="<", style=nextcord.ButtonStyle.secondary)
    async def prev(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.page_num -= 1
        await self.change_page(interaction)

    @nextcord.ui.button(label=">", style=nextcord.ButtonStyle.secondary)
    async def next(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.page_num += 1
        await self.change_page(interaction)

