# Weekly Online Puzzle Comp Bot!
A discord bot that runs a weekly competition!

This bot was created to be used for UNSW's Weekly Online Puzzle Competition: [Join Here](https://bit.ly/UNSW_PuzzleSoc)

## Features
- Start a competition where competitors get scheduled puzzles every week!
- Admins schedule puzzles to be released
- The bot can send a reminder for admins when a puzzle isn't scheduled

## Setup to run the bot locally

### Requirements
- Docker and Docker Compose
- A Discord bot token and a server where the bot is installed

### Configuration
Copy the .env.example file:

    cp .env.example .env

Then, replace the fields with the appropriate values

| Variable | Meaning |
|---|---|
| `DISCORD_TOKEN` | Your bot token |
| `CHANNEL_ID` | Channel where puzzles are released |
| `REMINDER_CHANNEL` | Channel where execs are reminded of puzzles |
| `EXEC_ROLE` | The name of the role given to competition admins |

`CHANNEL_ID` and `REMINDER_CHANNEL` are defaults that only seed the first run.

### Run

    docker compose up --build

`data/` is mounted as a volume that stores `comp.json` (settings for comp), so please do not delete the volume or alter `data/` unless you know what you are doing.


## Using the app
Call the slash command `/help`. If you have the `EXEC_ROLE` role as per `.env`, you will get a list of all commands, otherwise you will get a list of commands that competitors will use.

For a more in-depth explanation, see the [runkbook](docs/runbook.md)

⚠️ To make sure competitors cannot see the admin commands, please make sure you do not override command permissions in server settings. Click Server Settings -> Apps: Integrations -> Bots and Apps: Online Comp Bot -> Commands -> /admin to check permissions. An `EXEC_ROLE` override is fine. Any overridden role that is not `EXEC_ROLE` still cannot use the commands, but they can see them! 


## Development
If you wish to develop this bot, ensure you have python 3.12 or newer

Then, set up a [python venv](https://docs.python.org/3/library/venv.html).

You can run

    pip install -r requirements-dev.txt

which includes relevant testing packages, ruff for linting and watchfiles for file watching. Of course, you can use other tools instead if you want.

### Set up a database
The bot uses PostgreSQL for persistence of puzzles, competitors and submissions. To start up the db, just run

    docker compose up db -d

(the -d flag runs the container in detached mode)

Unless you want to develop within a Docker container, you'll need to connect the database to your app running locally. Add the following field to `.env`:

    DATABASE_URL=postgres://user:password@localhost:5432/db

### Connect to database
Access the database directly with a running container with

    docker exec -it db psql -U user -d db

### Testing
Ensure Docker is running, then do

    pytest -v --cov --cov-report=term-missing

which runs all the tests and gives a coverage score.

You can run unit tests even without Docker by doing

    pytest tests/unit

### Documentation
[**Click here for documentation**](docs/)

## Author
👤 Tim Wan
- Github: [iLoveAlgorithms](https://github.com/iLoveAlgorithms)


## License
See [LICENSE](https://github.com/iLoveAlgorithms/puzzle-comp-bot/blob/-/LICENSE)