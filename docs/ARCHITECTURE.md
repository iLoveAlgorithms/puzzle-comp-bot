# WOPC Bot System Architecture

## Project Structure and Data Flow

    ├── data/
    ├── docs/
    ├── src/
    │   ├── cogs/
    │   ├── db/
    │   ├── repos/
    │   ├── utils/
    │   ├── views/
    │   ├── comp.py
    │   └── config.py
    ├── tests/
    │   ├── integration/
    │   └── unit/
    ├── main.py
    └── ...

- `src/cogs` creates the actual slash commands that users will use.
    - `scheduler.py` is a special cog that uses task loops to send scheduled puzzle messages and reminders
- `src/db` establishes a connection pool to postgres and is a thin database caller to save repetition
- `src/repos` contains the actual dataclasses and queries to the database.
- `src/utils` contains small utility functions and whatnot. Currently, only timeutil exists which has a few handy functions and definitions about time
- `src/views` is the only place for Discord UI components such as views and modals, used by cogs for aesthetic messages.
- `src/comp.py` manages the state of the comp, including its status and which week it currently is. It maintains persistence by loading and saving to `data/comp.json`
- `src/config.py` just loads environment variables.
- `main.py` Just sets up the bot, comp configuration and connection to database and starts the bot.

For info on the project infrastructure, see [Development](DEVELOPMENT.md).

## Design Decisions and Justifications
#### Reminders are sent to remind competition admins to schedule puzzles
I used the observer pattern to subscribe to updates of the comp so that reminders are sent as the comp requires. \
Reasoning: This solves the problem I had as an exec where we almost forgot to schedule puzzles. I used observer pattern since it reduces the number of reminder loop runs to once every day at the reminder time, and updates are rare. This is unlike the puzzle release loop, which checks the database every minute. For puzzle messages, a per-puzzle timer would need to be rebuilt every time the release is rescheduled, which is impractical.

#### Only one comp can run at a time.
This is ensured by making `Comp` a singleton class, backed on a JSON file, which is enough to store everything. If multiple comps or servers are needed, this structure will have to change (perhaps migration to Postgres?) \
Reasoning: PuzzleSoc hosts one comp in the server.

#### Comp configs have defaults in `src/comp.py` but are read from `data/comp.json` after first run.
`.env` channel IDs only populate default values. Other default values align with the current format of Puzzle Society comps. \
Reasoning: I will not maintain this bot forever. Worst case, if no devs can maintain the bot in future, I want a way for them to change the configuration easily, even if at this exact moment I haven't coded it up yet. For a while, the defaults will suffice.

#### Puzzle Ids are in the form `W{week}_{type}`.
Reasoning: Reduces fields in Postgres and ensures uniqueness of each release. Properties in `Puzzle` can get just the week or type.

#### All datetimes are timezone-aware and set to `Australia/Sydney` time.
Reasoning: Release times are computed from the schedule and must be correct for comps in Sydney regardless of where the server runs

## Limitations
- `admin end_comp` does not yet clear puzzles, so the next comp will have the existing puzzles as still part of the comp. Fix soon
- URLs for images may expire if using the Discord CDN ([#6](https://github.com/iLoveAlgorithms/puzzle-comp-bot/issues/6))
- No comp settings update features yet. ([#7](https://github.com/iLoveAlgorithms/puzzle-comp-bot/issues/7))
- Puzzles can't be edited outside of rescheduling - must delete and add again. ([#8](https://github.com/iLoveAlgorithms/puzzle-comp-bot/issues/8))
- No player features yet.