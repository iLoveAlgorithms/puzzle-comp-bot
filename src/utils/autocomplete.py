"""Shared autocomplete callbacks"""

from discord import Interaction, app_commands


async def type_autocomplete(
    interaction: Interaction, current: str
) -> list[app_commands.Choice[str]]:
    comp = interaction.client.comp
    return [
        app_commands.Choice(name=t, value=t)
        for t in comp.puzzle_types
        if current.lower() in t.lower()
    ][:25]
