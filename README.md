<div align="center">

# Night Flight

**A 2.5D Christmas game in pure Python. Every sprite and every note is generated in code.**

[![CI](https://github.com/olexpr0/christmas-game/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/olexpr0/christmas-game/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![pygame-ce 2.5.8](https://img.shields.io/badge/pygame--ce-2.5.8-2FBF8F)](https://pyga.me/)
[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64)](https://docs.astral.sh/ruff/)
[![License: MIT](https://img.shields.io/badge/license-MIT-FFC94A)](LICENSE)

<img src="docs/images/title.png" alt="Title screen: Santa's sleigh above a snowy village at night" width="800">

[Quick start](#quick-start) · [Controls](#controls) · [How to play](#how-to-play) · [How it works](#how-it-works) · [Contributing](#contributing)

</div>

It is Christmas Eve and the towns below are asleep. Fly the sleigh, drop gifts down the chimneys
that are still waiting, dodge towers, drones and lightning, and on the last night hunt down Krampus
before he turns the gifts into coal.

## Features

- **Six nights and an endless mode.** Each night has its own palette, hazards and difficulty curve.
- **No asset files.** Houses, characters and skies are drawn by code; music and sound effects are synthesized with numpy.
- **Forgiving aim.** The crosshair locks onto nearby chimneys, and a throw pressed a moment too early waits for the lock.
- **Score streaks.** Hits without a miss raise the multiplier up to ×5.
- **Elf workshop.** Spend the stars you collect on six upgrades with four levels each.
- **A boss fight.** Krampus has three attack phases and calls in drones.
- **Chase and first-person views**, switchable in flight.

| | |
|:---:|:---:|
| <img src="docs/images/metropolis.png" alt="Neon metropolis with skyscrapers" width="400"><br>Night 4: Neon metropolis | <img src="docs/images/aurora.png" alt="Snowy town under the aurora" width="400"><br>Night 5: Under the aurora |
| <img src="docs/images/krampus.png" alt="Krampus fight under a red moon" width="400"><br>Night 6: Krampus chase | <img src="docs/images/workshop.png" alt="Elf workshop with sleigh upgrades" width="400"><br>Elf workshop |

## Quick start

You need [Python](https://www.python.org/downloads/) 3.12 or newer.

```bash
git clone https://github.com/olexpr0/christmas-game.git
cd christmas-game
python -m pip install -r requirements.txt
python main.py
```

The first launch takes a few seconds longer because the game renders its soundtrack. The result is cached for later launches.

> [!NOTE]
> The game is developed and tested on Windows. The code has no hard dependency on it, but Linux and macOS
> are untested. Reports and fixes are welcome.

## Controls

The whole game works with the keyboard alone. The mouse gives you more precise aim.

| Action | Keyboard | Mouse |
|---|---|---|
| Fly | <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> or arrow keys | |
| Throw a gift | <kbd>Space</kbd> | Left button, at the cursor |
| Throw a snowball | <kbd>F</kbd> | Right button, towards the cursor |
| Boost | <kbd>Shift</kbd> | |
| Switch view | <kbd>V</kbd> | |
| Pause | <kbd>Esc</kbd> | |
| Full screen | <kbd>F11</kbd> | |

## How to play

1. **Find a waiting house.** A shaft of golden light marks its chimney, and an arrow points to the nearest one.
2. **Line up.** When golden brackets close around the chimney, the throw is sure to hit.
3. **Throw.** A throw that was accurate before the assist kicked in earns a "Perfect!" bonus.
4. **Reach dawn.** Deliver the required number of gifts before the night ends. On night 6 you have to defeat Krampus instead.

Along the way:

| Pickup or hazard | What it does |
|---|---|
| Star | Points, and currency for the elf workshop |
| Red sack | Six more gifts |
| Gingerbread heart | Restores one heart |
| Tower, drone, crow, lightning, coal | Costs one heart and resets your streak |

Snowballs take down drones, crows and coal, and they are the only way to hurt Krampus.

**Rating.** Completing a night earns one star. Delivering 130% of the goal earns two, and 160% with at most one
crash earns three. On the Krampus night you get two stars for at most two crashes, and three for a clean flight
that also meets the delivery goal.

## Save data

Progress, settings and the audio cache are stored in one folder:

| System | Location |
|---|---|
| Windows | `%APPDATA%\NightFlight` |
| Other | `~/NightFlight` |

Delete `save.json` to start over, or `audio_cache` to render the audio again. The game does not connect to the network.

## How it works

The game computes each 1280×720 frame on the CPU with [pygame-ce](https://pyga.me/), and SDL scales it to the
window on the GPU (Direct3D 11 on Windows). There are no 3D models: flat sprites are projected with a
pinhole camera, faded into fog and drawn from back to front.

```
main.py             entry point
night_flight/
  app.py            window, loading, main loop
  config.py         constants: screen, camera, physics, design tokens
  core/             camera, input, sprite cache, particles, fonts, scenes, saves
  art/              procedural graphics: houses, towers, characters, items, sky
  audio/            synthesizer, compositions, playback
  world/            nights, entities, route generator, weather, world logic, renderer
  gameplay/         sleigh, throw ballistics, score, upgrades
  ui/               widgets and HUD
  scenes/           title, map, flight, results, workshop, settings, controls
tests/              game logic tests (no window needed)
```

Read more:

- [Architecture](docs/ARCHITECTURE.md): layers, the life of a frame, rendering, and how to add a night, an upgrade or a sound
- [Visual design](docs/DESIGN.md): colors, typography and layout rules

## Contributing

Bug reports, ideas and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers the setup, checks and conventions.

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
```

## Credits

The melodies are in the public domain; the arrangements are original and generated in code.

- "Silent Night" by Franz Xaver Gruber
- "Shchedryk" ("Carol of the Bells") by Mykola Leontovych
- "Jingle Bells" by James Lord Pierpont

Built with [pygame-ce](https://github.com/pygame-community/pygame-ce) and [NumPy](https://numpy.org/).

## License

Released under the [MIT License](LICENSE).
