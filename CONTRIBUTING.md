# Contributing to Night Flight

Thanks for your interest in the project. Bug reports, balance feedback, documentation fixes and code are all welcome.

## Reporting a bug

Open an [issue](https://github.com/olexpr0/christmas-game/issues) and include:

- what you did, what you expected and what happened instead
- your operating system and the output of `python --version`
- the full traceback if the game crashed, or a screenshot if something looks wrong

For a larger feature, open an issue before you write the code so we can agree on the direction first.

## Development setup

You need Python 3.12 or newer and Git.

```bash
git clone https://github.com/olexpr0/christmas-game.git
cd christmas-game
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows or `source .venv/bin/activate` elsewhere, then:

```bash
python -m pip install -e ".[dev]"
python main.py
```

## Checks

Run both before you open a pull request:

```bash
python -m pytest -q
python -m ruff check .
```

The tests use SDL's dummy drivers, so they need neither a window nor a sound card. The full suite takes about a
minute, most of it in the test that flies through every night. To skip that one while you work:

```bash
python -m pytest -q -k "not smoke"
```

## Conventions

- **Language.** Code, comments, UI text and documentation are in English.
- **Comments** explain why, not what. Give units for physical values, for example `[m]` or `[px]`.
- **Units.** The world is measured in meters and seconds. Convert to pixels only through `Camera.project`.
- **Assets.** Graphics and audio are generated in code. Please do not add image or sound files to the game.
- **Randomness.** World generation goes through a seeded `random.Random`, so a seed always gives the same route.
- **Layers.** Lower layers do not import higher ones. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- **UI changes** follow the rules in [docs/DESIGN.md](docs/DESIGN.md).
- **Tests.** Add or update a test when you change game logic.

## Pull requests

1. Fork the repository and create a branch from `dev`.
2. Keep each pull request to one topic.
3. Use [Conventional Commits](https://www.conventionalcommits.org/), for example `feat(world): add hot-air balloons` or `fix(ui): align the score`.
4. Describe what changed and why. Add a screenshot for visual changes.
5. Open the pull request against `dev`.

By contributing you agree that your work is released under the [MIT License](LICENSE).
