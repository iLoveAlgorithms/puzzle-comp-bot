import discord

from .confirm import ConfirmView


class MessageConfirm(ConfirmView):
    def __init__(self, interaction: discord.Interaction, text: str, default: str):
        preview = discord.ui.TextDisplay(f"> {default}")
        self.preview = preview
        super().__init__(interaction, discord.ui.TextDisplay(f"### {text}"), preview)
        self.text = default

        edit = discord.ui.Button(
            label="Edit", emoji="✏️", style=discord.ButtonStyle.secondary
        )
        edit.callback = self._edit
        self.choices.add_item(edit)

    async def _edit(self, interaction: discord.Interaction):
        field = discord.ui.TextInput(
            label="Message",
            style=discord.TextStyle.paragraph,
            default=self.text,
            max_length=1000,
        )
        modal = discord.ui.Modal(title="Edit message")
        modal.add_item(field)

        async def on_submit(modal_interaction: discord.Interaction):
            self.text = field.value
            self.preview.content = f"> {self.text}"
            await modal_interaction.response.edit_message(view=self)

        modal.on_submit = on_submit
        await interaction.response.send_modal(modal)
