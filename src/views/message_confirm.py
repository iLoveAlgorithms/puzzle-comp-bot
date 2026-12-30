from discord import ButtonStyle, Interaction, TextStyle, ui

from .confirm import ConfirmView


class MessageConfirm(ConfirmView):
    """ConfirmView that previews an editable message before accepting."""

    def __init__(self, interaction: Interaction, text: str, default: str):
        preview = ui.TextDisplay(f"> {default}")
        self.preview = preview
        super().__init__(interaction, ui.TextDisplay(f"### {text}"), preview)
        self.text = default

        edit = ui.Button(label="Edit", emoji="✏️", style=ButtonStyle.secondary)
        edit.callback = self._edit
        self.choices.add_item(edit)

    async def _edit(self, interaction: Interaction):
        field = ui.TextInput(
            label="Message",
            style=TextStyle.paragraph,
            default=self.text,
            max_length=1000,
        )
        modal = ui.Modal(title="Edit message")
        modal.add_item(field)

        async def on_submit(modal_interaction: Interaction):
            self.text = field.value
            self.preview.content = f"> {self.text}"
            await modal_interaction.response.edit_message(view=self)

        modal.on_submit = on_submit
        await interaction.response.send_modal(modal)
