# Manual
Covers how to use the bot and all functionality

## Competitions
Everything about the bot starts with configuring and starting the competition. To start a comp, run

    /admin start_comp

If you need to emergency-finish the comp, or start a new comp, run

    /admin end_comp

The command also asks for confirmation. Currently, the command does not delete puzzles from the old comp but that will change next update.

To get the details of the currently running comp, run

    /admin comp_details

⚠️ There are no competition configuration edit functionality right now outside of the start date/name, but this is being worked on.
- Whilst no configuration commands exist in the bot yet, you can edit `data/comp.json` while the bot is stopped
- Release and reminder templates are stored there as `release_message` and `reminder_message`. The following placeholders get filled in
    - Release message: `{week}` `{type}` `{id}` `{writer}` `{link}` `{comp}`
    - Reminder message: `{week}` `{day}` `{hours}` `{comp}`



## Puzzles and Scheduling
The main use of this bot is to add puzzles to the comp, which schedules them for release on a date specified by the comp configuration.

To add a puzzle for scheduling, run

    /admin add_puzzle

and fill in the relevant fields - each field has a description. A message will then be scheduled to be sent to the competition channel. The bot computes the scheduled release time by checking
- the week number you enter,
- the weekday associated with the puzzle type in the comp's schedule, and
- the release time specified in the config.

If the bot is down when release time arrives, the bot will send the message immediately upon startup. If you add a puzzle and the scheduled release time is before the current time, the bot asks for confirmation before adding the puzzle to the comp.

To delete a puzzle and prevent it from being released, run

    /admin delete_puzzle

To get a list of all puzzles currently in the comp, run

    /admin list_puzzles

To reschedule the time a particular puzzle releases, run

    /admin reschedule_puzzle

This will open a modal to input a new day (in the same week) and/or a new time. Once you submit the new time, you will be asked if you also want to write a message to notify competitors about the reschedule.