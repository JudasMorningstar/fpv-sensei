# Contributing

Thanks for helping. fpv-sensei is small, so contributing should be easy.

## Good first contributions

- **Bug reports.** Include what you ran, what you expected, and the output. If a flight was
  scored wrongly, attach the flight CSV if you're happy to share it.
- **New drills.** Add a dictionary to `make_tracks.py` (see [docs/drills.md](docs/drills.md#making-your-own-drill)),
  fly it a few times, and include a `python3 tracks.py` session report in the pull request so
  others can see it's flyable.
- **Windows and Linux.** The main pieces are the Liftoff and Steam folder paths (`tracks.py`,
  `import_replays.py`) and the voice (`Voice` in `coach.py`, which uses macOS `say`).
- **More maps.** Default spawn points and ceiling heights for maps other than Minus Two
  (`DEFAULT_SPAWN` and `CEILING_M` in `tracks.py`).
- **Corrections** to [docs/liftoff-formats.md](docs/liftoff-formats.md).

## Ground rules

- **Python standard library only.** No `pip install`. That keeps setup to "clone and run".
- **Small, focused changes.** One feature or fix per pull request.
- **Keep thresholds as named constants** at the top of the file, with a comment saying what they
  mean.
- **Advice must be checkable.** New coaching advice needs a source with a timestamp or page, and
  it goes in as `unverified` (see [docs/lessons.md](docs/lessons.md)). Use your own summary
  and short quotes only. Don't commit transcripts or copied text.
- **Don't modify Liftoff.** fpv-sensei reads telemetry and writes the same files the game's own
  editor writes. Patches to the game itself won't be accepted.
- **Never commit flight data** (`sessions/`, `replays/`). Both are git-ignored.

## Checking your change

There's no test suite yet. Before opening a pull request:

```sh
python3 -m py_compile *.py analysis/*.py
python3 debrief.py <a flight of yours>
python3 tracks.py <a session date>
```

If you changed a detector or the coach, compare the output on a few of your own flights before
and after.
