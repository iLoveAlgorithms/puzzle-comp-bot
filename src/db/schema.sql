CREATE TABLE IF NOT EXISTS Players (
    player_id VARCHAR(255) NOT NULL UNIQUE,
    points BIGINT,
    PRIMARY KEY(player_id)
);

CREATE TABLE IF NOT EXISTS Puzzles (
    puzzle_id VARCHAR(255) NOT NULL UNIQUE,
    image_url VARCHAR(255) NOT NULL,
    answer VARCHAR(255) NOT NULL,
    author VARCHAR(255) NOT NULL,
    link VARCHAR(255),
    PRIMARY KEY(puzzle_id)
);

CREATE TABLE IF NOT EXISTS Submissions (
    player_id VARCHAR(255) NOT NULL UNIQUE,
    puzzle_id VARCHAR(255) NOT NULL UNIQUE,
    submission_time timestamptz NOT NULL,
    FOREIGN KEY (player_id) REFERENCES Players(player_id),
    FOREIGN KEY (puzzle_id) REFERENCES Puzzles(puzzle_id)
);

CREATE TABLE IF NOT EXISTS Comp (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),  -- can only be one row
    name VARCHAR(255) NOT NULL,
    channel_id BIGINT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    release_time TIME NOT NULL DEFAULT '17:00',
    alert INTERVAL            -- NULL = no alert scheduled
);