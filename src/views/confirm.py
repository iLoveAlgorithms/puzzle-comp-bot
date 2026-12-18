import nextcord

class ConfirmView(nextcord.ui.View):
    def __init__(self, interaction: nextcord.Interaction, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.value: bool | None = None
    
    async def interaction_check(self, presser: nextcord.Interaction) -> bool:
        if presser.user.id != self.interaction.user.id:
            await presser.send("Only user who ran can respond", ephemeral=True)
            return False
        return True

    @nextcord.ui.button(label="Accept", style=nextcord.ButtonStyle.success)
    async def accept(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.value = True
        await interaction.response.defer()
        self.stop()

    @nextcord.ui.button(label="Cancel", style=nextcord.ButtonStyle.danger)
    async def cancel(self, _b: nextcord.ui.Button, interaction: nextcord.Interaction):
        self.value = False
        await interaction.response.defer()
        self.stop()

    async def on_timeout(self):
        await self.interaction.edit_original_message(
            content="Command timed out! No action performed",
            embed=None,
            view=None,
        )