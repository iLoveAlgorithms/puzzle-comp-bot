import os

from dotenv import load_dotenv

load_dotenv(override=True)

config: dict = {
    "DISCORD_TOKEN": os.environ["DISCORD_TOKEN"],
    "DATABASE_URL": os.environ["DATABASE_URL"],
    "CHANNEL_ID": os.environ["CHANNEL_ID"],
    "REMINDER_CHANNEL": os.environ["REMINDER_CHANNEL"],
    "EXEC_ID": os.environ["EXEC_ID"],
}
