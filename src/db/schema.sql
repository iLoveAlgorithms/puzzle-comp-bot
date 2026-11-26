CREATE TABLE IF NOT EXISTS Players (
    player_id VARCHAR(255),
    points BIGINT,
    PRIMARY KEY(player_id)
);

CREATE TABLE IF NOT EXISTS Puzzles (
    puzzle_id SERIAL NOT NULL UNIQUE,
    img_url VARCHAR(255) NOT NULL,
    PRIMARY KEY(puzzle_id)
);

CREATE TABLE IF NOT EXISTS Submissions (
    player_id VARCHAR(255),
    puzzle_id SERIAL NOT NULL UNIQUE,
    submission_time timestamptz NOT NULL,
    FOREIGN KEY (player_id) REFERENCES Players(player_id),
    FOREIGN KEY (puzzle_id) REFERENCES Puzzles(puzzle_id)
);