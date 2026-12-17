import nextcord

class PaginationView(nextcord.ui.View):
    def __init__(self, pages):
        super().__init__()

        self.page_num = 0
        self.pages = pages
        self.prev.disabled = True
        self.next.disabled = self.page_num == len(self.pages) - 1

    def toggle_buttons(self):
        self.prev.disabled = self.page_num == 0
        self.next.disabled = self.page_num == len(self.pages) - 1

    @nextcord.ui.button(label="<", style=nextcord.ButtonStyle.secondary)
    async def prev(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        await interaction.response.defer()

        self.page_num -= 1
        self.toggle_buttons()

        await interaction.followup.edit_message(
            message_id=interaction.message.id, embed=self.pages[self.page_num], view=self
        )

    @nextcord.ui.button(label=">", style=nextcord.ButtonStyle.secondary)
    async def next(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        await interaction.response.defer()
        self.page_num += 1
        self.toggle_buttons()

        await interaction.followup.edit_message(
            message_id=interaction.message.id, embed=self.pages[self.page_num], view=self
        )
