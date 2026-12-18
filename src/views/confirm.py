import discord

# TODO: USE COMPONENTSV2 
class ConfirmView(discord.ui.View):
    def __init__(self, interaction: discord.Interaction, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.accepted: bool | None = None
        self.message: discord.Message | None = None

    async def prompt(self, **kwargs) -> bool | None:
        if self.interaction.response.is_done():
            self.message = await self.interaction.followup.send(view=self, wait=True, **kwargs)
        else:
            await self.interaction.response.send_message(view=self, **kwargs)
            self.message = await self.interaction.original_response()

        await self.wait()
        return self.accepted
    
    async def interaction_check(self, presser: discord.Interaction) -> bool:
        if presser.user.id != self.interaction.user.id:
            await presser.response.send_message("Only user who ran can respond", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, _b: discord.ui.Button):
        self.accepted = True
        await interaction.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, _b: discord.ui.Button):
        self.accepted = False
        await interaction.response.edit_message(view=None)
        self.stop()

    async def on_timeout(self):
        if self.message:
            try:
                await self.message.edit(
                    content="Command timed out! No action performed",
                    embed=None,
                    view=None,
                )
            except discord.HTTPException:
                pass