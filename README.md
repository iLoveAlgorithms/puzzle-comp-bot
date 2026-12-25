# Weekly Online Puzzle Comp Bot!!!
A discord bot that runs a weekly competition!

This bot was created to be used for UNSW's Weekly Online Puzzle Competition: [Join Here](https://bit.ly/UNSW_PuzzleSoc)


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
| `EXEC_ID` | The name of the role given to competition admins |

`CHANNEL_ID` and `REMINDER_CHANNEL` are defaults that will be overwritten after first use, so changing `.env` after has no effect

### Run

    docker compose up --build

`data/` is mounted as a volume that stores `comp.json` (settings for comp), so please do not delete the volume or alter `data/` unless you know what you are doing.


## Using the app
Call the slash command `/help`. If you have the `EXEC_ID` role as per `.env`, you will get a list of all commands, otherwise you will get a list of commands the competitor will use.

⚠️ To make sure competitors cannot see the admin commands, please make sure you do not override command permissions in server settings. Click Server Settings -> Apps: Integrations -> Bots and Apps: Online Comp Bot -> Commands -> /admin to check permissions. An `EXEC_ID` override is fine. Any overridden role that is not `EXEC_ID` still cannot use the commands, but they can see them! 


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

    pytest -v --cov --cov-report=term-missing

will work out of box and give a coverage score.


## Author
👤 Tim Wan 
- Github: [iLoveAlgorithms](https://github.com/iLoveAlgorithms)


## License
See [LICENSE](https://github.com/iLoveAlgorithms/puzzle-comp-bot/blob/-/LICENSE)