from datetime import datetime, timedelta

import discord
from discord import Interaction, ui

from src.utils.timeutil import DAYS, TZ, now

from .confirm import ConfirmView


class RescheduleModal(ui.Modal, title="Reschedule puzzle"):
    """Asks for a day and time. Access picked time in .value or None if invalid."""

    def __init__(self, original: datetime):
        original = original.astimezone(TZ)
        super().__init__(timeout=300)
        self.value: datetime | None = None
        self.interaction: Interaction | None = None
        self.week_start = original.date() - timedelta(days=original.weekday())

        self.day_select = ui.Select(
            options=[
                discord.SelectOption(
                    label=d, value=str(i), default=i == original.weekday()
                )
                for i, d in enumerate(DAYS)
            ]
        )
        self.time_input = ui.TextInput(default=f"{original:%H:%M}", max_length=5)
        self.add_item(ui.Label(text="Day", component=self.day_select))
        self.add_item(ui.Label(text="Time (HH:MM)", component=self.time_input))

    async def on_submit(self, interaction: Interaction):
        try:
            new_time = datetime.strptime(self.time_input.value.strip(), "%H:%M").time()
        except ValueError:
            await interaction.response.send_message(
                "Invalid time! Use HH:MM, e.g. 17:00", ephemeral=True
            )
            self.stop()
            return
        new_date = self.week_start + timedelta(days=int(self.day_select.values[0]))

        self.value = datetime.combine(new_date, new_time, tzinfo=TZ)
        self.interaction = interaction
        self.stop()


class RescheduleConfirm(ConfirmView):
    """ConfirmView with an edit button that checks release time.

    Past time will release immediately.
    """

    def __init__(
        self,
        interaction: Interaction,
        title: str,
        description: str,
        original: datetime,
    ):
        self.value = original.astimezone(TZ)
        self.preview = ui.TextDisplay(self._preview_text())
        super().__init__(
            interaction,
            ui.TextDisplay(f"### {title}"),
            ui.TextDisplay(description),
            self.preview,
        )

        edit = ui.Button(label="Edit", emoji="✏️", style=discord.ButtonStyle.secondary)
        edit.callback = self._edit
        self.choices.add_item(edit)

    def _preview_text(self) -> str:
        if self.value <= now():
            return "> 🚨 Will release immediately!\n"
        ts = int(self.value.timestamp())
        return f"> 🔔 Will release on <t:{ts}:F> (<t:{ts}:R>)\n"

    async def _edit(self, interaction: Interaction):
        modal = RescheduleModal(self.value)
        await interaction.response.send_modal(modal)
        await modal.wait()
        if modal.value is None:
            return
        self.value = modal.value
        self.preview.content = self._preview_text()
        await modal.interaction.response.edit_message(view=self)
