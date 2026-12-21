from datetime import date, datetime

from discord import Colour, Interaction, ui

from src.settings import Settings
from src.utils.timeutil import TZ

from .confirm import ConfirmView


def comp_items(
    settings: Settings, title: str | None = None, start: date | None = None
) -> list[ui.Item]:
    title = title or f"## 🏆 {settings.name} Comp"
    start = start or settings.start_date
    timestamp = int(
        datetime.combine(start, settings.release_time, tzinfo=TZ).timestamp()
    )
    if settings.reminder:
        reminders = f"{int(settings.reminder.total_seconds() // 3600)} hours before each release"
    else:
        reminders = "Off"
    days = {d: p for d, p in settings.schedule.items() if p}
    schedule = "\n".join(f"> **{d}:** {' or '.join(p)}" for d, p in days.items())

    return [
        ui.TextDisplay(f"{title}"),
        ui.Separator(),
        ui.TextDisplay(
            f"**📅  Start date:** <t:{timestamp}:D>\n"
            f"**⏳  Duration:** {settings.weeks} weeks\n"
            f"**⌚  Release time:** <t:{timestamp}:t>\n"
            f"**📢  Channel:** <#{settings.channel_id}>\n"
            f"**🔔  Reminders:** {reminders}\n"
            f"**📖  Reminder channel:** <#{settings.reminder_channel}>\n"
            f"**🗓️  Schedule:** {len(days)} puzzles per week\n"
            f"{schedule}\n"
        ),
    ]


class CompConfirm(ConfirmView):
    def __init__(
        self,
        interaction: Interaction,
        settings: Settings,
        name: str,
        start: date,
    ):
        super().__init__(
            interaction, *comp_items(settings, f"## Start {name} Comp?", start)
        )


class CompDetails(ui.LayoutView):
    def __init__(self, settings: Settings):
        super().__init__()
        self.add_item(
            ui.Container(
                *comp_items(settings),
                ui.TextDisplay(f"📍 **Status:** {settings.status_text}"),
                accent_colour=Colour.random(),
            )
        )
