# Quick Start
This guide is for setting up and running the bot locally. Once the bot is set up, or if you are using the deployed version, please refer to the **[manual](MANUAL.md)**

## Requirements
To get started, please ensure you have the following
- Docker and Docker Compose installed
- A Discord bot token and a server with your bot added to it

## Configuration
Copy the .env.example file:

    cp .env.example .env

Then, replace the fields with the appropriate values

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Your bot token |
| `CHANNEL_ID` | Channel where puzzles will release |
| `REMINDER_CHANNEL` | Channel where execs are reminded of puzzles |
| `EXEC_ROLE` | The name of the role given to competition admins |

`CHANNEL_ID` and `REMINDER_CHANNEL` are defaults that only seed the first run.

The `DATABASE_URL` environment variable is supplied by compose, so it is not needed.

## Run
That is all that is needed to set up the app! Now, just start the app by running

    docker compose up --build

## Things to be aware about
### Admin commands visibility
⚠️ This bot does not allow users without the `EXEC_ROLE` to use admin-related commands. However, Discord has the final say on permissions, so competitors may still be able to see admin commands even if they can't run them (by default they *shouldn't* be able to see). To make sure, click Server Settings -> Apps: Integrations -> Bots and Apps: Online Comp Bot -> Commands -> /admin and ensure that Role & Member Overrides does not have unsuited roles. You can always check by viewing server as a specific role.

### Local state and persistence
The state of the competition survives restarts in `data/comp.json` and puzzles persist in PostgreSQL.
⚠️ `data/` is mounted as a volume that stores `comp.json` (settings for comp), so please do not delete the volume or alter `data/` unless you know what you are doing.
