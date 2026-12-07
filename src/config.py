import os
from dotenv import load_dotenv

load_dotenv(override=True)

config: dict = {
    "DISCORD_TOKEN": os.environ["DISCORD_TOKEN"],
    "DATABASE_URL": os.environ["DATABASE_URL"],
    "WOPC_CHANNEL_ID": int(os.environ["WOPC_CHANNEL_ID"]),

}
