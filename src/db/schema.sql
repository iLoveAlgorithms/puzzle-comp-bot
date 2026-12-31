CREATE TABLE IF NOT EXISTS Players (
    player_id VARCHAR(255) NOT NULL UNIQUE,
    points BIGINT,
    PRIMARY KEY(player_id)
);

CREATE TABLE IF NOT EXISTS Puzzles (
    puzzle_id VARCHAR(255) NOT NULL UNIQUE,
    image_url VARCHAR(255) NOT NULL,
    answer VARCHAR(255) NOT NULL,
    writer VARCHAR(255) NOT NULL,
    link VARCHAR(255),
    release_time TIMESTAMPTZ NOT NULL,
    released BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY(puzzle_id)
);

-- TODO: FIX
CREATE TABLE IF NOT EXISTS Submissions (
    player_id VARCHAR(255) NOT NULL,
    puzzle_id VARCHAR(255) NOT NULL,
    guess VARCHAR(255) NOT NULL,
    accepted BOOLEAN NOT NULL,
    submission_time TIMESTAMPTZ NOT NULL,
    FOREIGN KEY (player_id) REFERENCES Players(player_id),
    FOREIGN KEY (puzzle_id) REFERENCES Puzzles(puzzle_id)
);
