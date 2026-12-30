import discord
from discord import Colour, Interaction, ui


class ConfirmView(ui.LayoutView):
    """Yes/No prompt. `await view.prompt()` gives True, False or None on timeout."""

    def __init__(
        self,
        interaction: Interaction,
        *items: ui.Item,
        timeout: float = 120,
    ):
        super().__init__(timeout=timeout)
        self.interaction = interaction
        self.accepted: bool | None = None
        self.message: discord.Message | None = None

        self.yes = ui.Button(label="✔", style=discord.ButtonStyle.success)
        self.no = ui.Button(label="✘", style=discord.ButtonStyle.danger)
        self.yes.callback = self._yes
        self.no.callback = self._no
        self.choices = ui.ActionRow(self.yes, self.no)

        self.add_item(
            ui.Container(
                *items, ui.Separator(), self.choices, accent_colour=Colour.random()
            ),
        )

    async def prompt(self) -> bool | None:
        if self.interaction.response.is_done():
            self.message = await self.interaction.followup.send(view=self, wait=True)
        else:
            await self.interaction.response.send_message(view=self)
            self.message = await self.interaction.original_response()

        await self.wait()
        return self.accepted

    async def interaction_check(self, presser: Interaction) -> bool:
        if presser.user.id != self.interaction.user.id:
            await presser.response.send_message(
                "Only user who ran can respond", ephemeral=True
            )
            return False
        return True

    def _lock(self, chosen: ui.Button | None = None):
        for button in self.choices.children:
            button.disabled = True
            if button is not chosen:
                button.style = discord.ButtonStyle.secondary

    async def _resolve(self, interaction: Interaction, accepted: bool):
        self.accepted = accepted
        self._lock(self.yes if accepted else self.no)
        await interaction.response.edit_message(view=self)
        self.stop()

    async def _yes(self, interaction: Interaction):
        await self._resolve(interaction, True)

    async def _no(self, interaction: Interaction):
        await self._resolve(interaction, False)

    async def on_timeout(self):
        self.clear_items()
        self.add_item(
            ui.Container(ui.TextDisplay("### Command timed out! No action performed"))
        )
        try:
            await self.message.edit(view=self)
        except discord.HTTPException:
            pass


class TextConfirm(ConfirmView):
    """ConfirmView for a plain-text question."""

    def __init__(self, interaction: Interaction, text: str, *, timeout: float = 120):
        super().__init__(interaction, ui.TextDisplay(f"## {text}"), timeout=timeout)
