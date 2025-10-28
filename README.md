# Big Data Assignment 5 — Redis

This repository contains a working solution for the Redis assignment. It loads users and scores into Redis and implements the required queries using idiomatic Redis data structures.

## Contents
- `redis_assignment.py` — main script with connect, load, and query methods
- `users.txt` — user profile dataset (Redis Hash per user)
- `userscores.csv` — user scores dataset (Redis Sorted Sets per leaderboard)

## Prerequisites
- Redis server running locally (no auth)
- Python 3.10+ (project venv configured at `.venv/` if you used the provided tooling)
- Packages: `redis`, `pyparsing`

## Quick start
From the project folder:

```zsh
# (Optional) ensure Redis is up
redis-cli ping

# Run with workspace venv (if present)
./.venv/bin/python redis_assignment.py

# Or with your system Python
python redis_assignment.py
```

The script will:
- Connect to Redis on `localhost:6379`
- Load ~6k users to Redis Hashes (`user:{id}`)
- Load ~6k scores to Sorted Sets (`leaderboard:{id}`)
- Execute queries 1–5 and print results to the terminal

## Implemented queries
- Query 1: All attributes for a given user id (HGETALL)
- Query 2: Coordinates (longitude, latitude) for a user id (HGET)
- Query 3: Keys and last names where ids do not start with an odd number, using SCAN from cursor 1280
- Query 4: Females in China or Russia with latitude between 40 and 46 (manual filter over SCAN)
- Query 5: Email ids of top 10 players in `leaderboard:2` (ZREVRANGE)

## VS Code debugging
A launch config can be added under `.vscode/launch.json` (optional). Run and debug `redis_assignment.py` with breakpoints directly in VS Code.

## Notes
- The solution avoids RediSearch to keep compatibility with a vanilla Redis server.
- Datasets are large; first run will populate Redis and can take a moment.
- Re-running will overwrite hashes and ZSET members with the same keys.
