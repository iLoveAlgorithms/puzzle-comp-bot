from discord.ui import Container, LayoutView, Separator, TextDisplay


class HelpMenu(LayoutView):
    def __init__(self, paragraphs: list[str]):
        super().__init__()
        items = []
        for i, (heading, content) in enumerate(paragraphs):
            if i > 0:
                items.append(Separator())
            items.append(TextDisplay(f"## {heading}"))
            items.append(TextDisplay(content))

        self.add_item(Container(*items))
