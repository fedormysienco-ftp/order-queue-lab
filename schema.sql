CREATE TABLE IF NOT EXISTS run (
    run_id INTEGER PRIMARY KEY,
    rule_version VARCHAR(12) NOT NULL
);
CREATE TABLE IF NOT EXISTS job (
    run_id INTEGER NOT NULL REFERENCES run(run_id),
    code VARCHAR(24) NOT NULL,
    arrival INTEGER NOT NULL CHECK (arrival > 0),
    minutes INTEGER NOT NULL CHECK (minutes BETWEEN 1 AND 10080),
    due INTEGER NOT NULL CHECK (due BETWEEN 1 AND 10080),
    PRIMARY KEY (run_id, code),
    UNIQUE (run_id, arrival)
);
CREATE TABLE IF NOT EXISTS slot (
    run_id INTEGER NOT NULL,
    code VARCHAR(24) NOT NULL,
    pos INTEGER NOT NULL CHECK (pos > 0),
    finish INTEGER NOT NULL CHECK (finish > 0),
    delay INTEGER NOT NULL CHECK (delay >= 0),
    PRIMARY KEY (run_id, code),
    UNIQUE (run_id, pos),
    FOREIGN KEY (run_id, code) REFERENCES job(run_id, code)
);
CREATE TABLE IF NOT EXISTS review (
    run_id INTEGER NOT NULL,
    code VARCHAR(24) NOT NULL,
    decision VARCHAR(18) NOT NULL CHECK (decision IN ('accepted','reschedule','extra_station')),
    PRIMARY KEY (run_id, code),
    FOREIGN KEY (run_id, code) REFERENCES slot(run_id, code)
);

