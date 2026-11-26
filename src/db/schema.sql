DROP TABLE IF EXISTS players CASCADE;
DROP TABLE IF EXISTS puzzles CASCADE;
DROP TABLE IF EXISTS submissions CASCADE;

CREATE TABLE players (
    discord_id VARCHAR(255),
    points BIGINT,
    PRIMARY_KEY(discord_id)
)

CREATE TABLE puzzles (
    puzzle_id SERIAL NOT NULL UNIQUE,
    img_url VARCHAR(255) NOT NULL,
    PRIMARY_KEY(puzzle_id)
)

CREATE TABLE submissions (
    puzzle_id VARCHAR(255) NOT NULL REFERENCES puzzles ON DELETE CASCADE,    
    player VARCHAR(255) NOT NULL REFERENCES players ON DELETE CASCADE,
    submission_time timestamptz NOT NULL
)