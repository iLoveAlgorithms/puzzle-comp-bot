import discord

from datetime import datetime, timedelta

from src.utils.timeutil import DAYS, TZ

class RescheduleModal(discord.ui.Modal, title = "Reschedule puzzle"):
    def __init__(self, original: datetime):
        original = original.astimezone(TZ)
        super().__init__(timeout=300)
        self.value: datetime | None = None
        self.interaction: discord.Interaction | None = None
        self.week_start = original.date() - timedelta(days=original.weekday())

        self.day_select  = discord.ui.Select(options=[
            discord.SelectOption(label=d, value=str(i), default=i == original.weekday())
            for i, d in enumerate(DAYS)
        ])
        self.time_input = discord.ui.TextInput(default=f"{original:%H:%M}", max_length=5)
        self.add_item(discord.ui.Label(text="Day", component=self.day_select ))
        self.add_item(discord.ui.Label(text="Time (HH:MM)", component=self.time_input))


    async def on_submit(self, interaction: discord.Interaction):
        try:
            new_time = datetime.strptime(self.time_input.value.strip(), "%H:%M").time()
        except ValueError:
            await interaction.response.send_message("Invalid time! Use HH:MM, e.g. 17:00", ephemeral=True)
            self.stop()
            return
        new_date = self.week_start + timedelta(days=int(self.day_select.values[0]))

        self.value = datetime.combine(new_date, new_time, tzinfo=TZ)
        self.interaction = interaction
        self.stop()
