# import discord

# class PaginationView(discord.ui.LayoutView):
#     def __init__(self, interaction: discord.Interaction, pages,
#                  *rows: discord.ui.Item, timeout=300):
#         super().__init__(timeout=timeout)
#         self.interaction = interaction
#         self.pages = pages
#         self.page_num = 0
#         self.pages = pages

#         sself


#         self.update_widget()

#     def update_widget(self):
#         self.prev.disabled = self.page_num == 0
#         self.next.disabled = self.page_num == len(self.pages) - 1

#     async def update_page(self, interaction: discord.Interaction):
#         self.update_widget()
#         await interaction.response.edit_message(
#             embed=self.pages[self.page_num], view=self
#         )

#     @discord.ui.button(label="<", style=discord.ButtonStyle.secondary)
#     async def prev(self, interaction: discord.Interaction, _b: discord.ui.Button):
#         self.page_num -= 1
#         await self.update_page(interaction)

#     @discord.ui.button(label=">", style=discord.ButtonStyle.secondary)
#     async def next(self, interaction: discord.Interaction, _b: discord.ui.Button):
#         self.page_num += 1
#         await self.update_page(interaction)

#     async def on_timeout(self):
#         for item in self.children:
#             item.disabled = True
#         if self.message:
#             await self.message.edit(view=self)
