# Development

## Set up your dev environment
If you wish to develop this bot, ensure you have python 3.12 or newer

Then, create a [python venv](https://docs.python.org/3/library/venv.html).

You can run

    pip install -r requirements-dev.txt

which includes helpful testing packages, ruff for linting and watchfiles for file watching. Of course, you can use other tools instead but the rest of this guide uses these packages.

### Set up a database
The bot uses PostgreSQL for persistence of puzzles, competitors and submissions. To start up the db, just run

    docker compose up db -d

(the -d flag runs the container in detached mode)

Unless you want to somehow develop within a Docker container, you'll need to connect the database to your app running locally. Add the following field to `.env`:

    DATABASE_URL=postgres://user:password@localhost:5432/db

Compose supplies its own value in Docker, so it's for local runs only.

That's all you need to start development! To see the app in action just run

    python main.py

### Connect to database
Access the database directly with

    docker exec -it db psql -U user -d db

which will give you a CLI to check/edit the code directly.

## Infrastructure
### Compose
The [docker compose](../docker-compose.yml) file specifies the relation between the database and the app.

### Volumes
The bot is attached to 2 named volumes - `comp_data`, which currently only contains competition configuration, and `postgres_data`, which stores all puzzles added to the comp, player info and submissions

## Testing
Tests in the repo are split into unit tests and integration tests.

You can run only unit tests (even without Docker) by doing

    pytest tests/unit

Of course, always ensure full correctness of the code before adding a feature. Make sure Docker is running, and do

    pytest -v --cov --cov-report=term-missing

which runs all the tests and gives a coverage score.

Much of the project is time-sensitive, so test use time-machine to freeze the clock. For integration tests, testcontainers sets up a light Postgres instance instead of a mock.

### Linting
Included in the dev requirements is my beloved Ruff formatter. This repo is formatted to the default Ruff config. `ruff check .` lints and `ruff format .` styles.

## CI/CD
Currently, only CI tests are set up which runs tests, linting and format check on each pull request/merge to main.

CD is not implemented yet, but a pipeline to deploy to fly.io is in the works.

## Further Documentation
- For info on layout of the **project and design decisions**, see the **[architecture doc](ARCHITECTURE.md)**
- Familiarise yourself with the **[manual](MANUAL.md)** to learn what each user command does

## External Specs
- [Discord API reference](https://docs.discord.com/developers/reference)
- [Discord.py docs](https://discordpy.readthedocs.io/en/stable/)
- [PostgreSQL docs](https://www.postgresql.org/docs/)
- [Docker docs](https://docs.docker.com/)