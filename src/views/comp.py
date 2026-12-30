from datetime import date, datetime

from discord import Colour, Interaction, ui

from src.comp import Comp
from src.utils.timeutil import TZ

from .confirm import ConfirmView


def comp_items(
    comp: Comp, title: str | None = None, start: date | None = None
) -> list[ui.Item]:
    title = title or f"## 🏆 {comp.name} Comp"
    start = start or comp.start_date
    timestamp = int(datetime.combine(start, comp.release_time, tzinfo=TZ).timestamp())
    if comp.reminder:
        reminders = (
            f"{int(comp.reminder.total_seconds() // 3600)} hours before each release"
        )
    else:
        reminders = "Off"
    days = {d: p for d, p in comp.schedule.items() if p}
    schedule = "\n".join(f"> **{d}:** {' or '.join(p)}" for d, p in days.items())

    return [
        ui.TextDisplay(f"{title}"),
        ui.Separator(),
        ui.TextDisplay(
            f"**📅  Start date:** <t:{timestamp}:D>\n"
            f"**⏳  Duration:** {comp.weeks} weeks\n"
            f"**⌚  Release time:** <t:{timestamp}:t>\n"
            f"**📢  Channel:** <#{comp.channel_id}>\n"
            f"**🔔  Reminders:** {reminders}\n"
            f"**📖  Reminder channel:** <#{comp.reminder_channel}>\n"
            f"**🗓️  Schedule:** {len(days)} puzzles per week\n"
            f"{schedule}\n"
        ),
    ]


class CompConfirm(ConfirmView):
    """ConfirmView for checking if the comp config is correct."""

    def __init__(
        self,
        interaction: Interaction,
        comp: Comp,
        name: str,
        start: date,
    ):
        super().__init__(
            interaction, *comp_items(comp, f"## Start {name} Comp?", start)
        )


class CompDetails(ui.LayoutView):
    """Lists the details of the comp."""

    def __init__(self, comp: Comp):
        super().__init__()
        self.add_item(
            ui.Container(
                *comp_items(comp),
                ui.TextDisplay(f"📍 **Status:** {comp.status_text}"),
                accent_colour=Colour.random(),
            )
        )
