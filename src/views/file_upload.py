# import discord
# from discord import ui

# class UploadView(ui.Modal, title="Submit Files"):
#     # Wrap FileUpload in a Label inside the Modal
#     files = ui.Label(
#         text="Upload Attachments",
#         description="Attach up to 3 images or documents.",
#         component=ui.FileUpload(min_values=1, max_values=3, required=True),
#     )

#     async def on_submit(self, interaction: discord.Interaction):
#         # Access the uploaded discord.Attachment objects
#         uploaded_files = self.files.component.values
#         filenames = ", ".join(f.filename for f in uploaded_files)
        
#         await interaction.response.send_message(
#             f"Received {len(uploaded_files)} file(s): {filenames}",
#             ephemeral=True
#         )

# from .file_upload import UploadView as UploadView