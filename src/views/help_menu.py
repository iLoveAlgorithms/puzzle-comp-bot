from discord import Colour
from discord.ui import Container, LayoutView, Separator, TextDisplay


class HelpMenu(LayoutView):
    def __init__(self, paragraphs: list[tuple[str, list[str]]]):
        super().__init__()
        items = []
        for i, (heading, lines) in enumerate(paragraphs):
            if i > 0:
                items.append(Separator())
            items.append(TextDisplay(f"## {heading}"))
            items.append(TextDisplay("\n".join(lines)))

        self.add_item(Container(*items, accent_colour=Colour.random()))
