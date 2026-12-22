# Visual design

## Theme

Christmas Eve seen from a sleigh: sleeping worlds at night, warm windows and the first star.
In Polish tradition the Christmas Eve supper begins when that star appears, so the star is the leading motif
of the game. It is the currency, the menu cursor and the brightest point in the sky on every night.

## Color

The tokens live in `night_flight/config.py`.

| Token | Name | Hex | Role |
|---|---|---|---|
| `INK` | Night ink | `#0E1430` | Panel backgrounds, UI shadows |
| `DUSK` | Dusk navy | `#1F2A5C` | Secondary surfaces |
| `SNOW` | Moonlit snow | `#E8EEFF` | Text, snow |
| `STAR_GOLD` | Star gold | `#FFC94A` | Accent: targets, stars, selection |
| `CUTOUT_RED` | Cutout red | `#E8364F` | Danger, hearts, Krampus |
| `FIR_GREEN` | Fir green | `#2FBF8F` | Success, aurora |

Every night has its own sky and fog palette (`night_flight/art/palette.py`). The UI stays the same throughout.

## Typography

- **Bahnschrift** (DIN) for numbers, titles and the HUD. It is technical, quick to read and holds up in motion.
- **Segoe UI** for descriptions and hints.
- Text is written in sentence case, with no all-caps labels.

If a font is missing, `night_flight/core/fonts.py` falls back to Arial and then to the pygame default.

## Layout

- Menus are left-aligned in the lower part of the screen, over a real flight (the engine running in demo mode).
- The HUD sits in the four corners. The center stays clear for the crosshair and the chimneys.
- The night map is a flight route. Its nodes are rosettes inspired by the paper cutouts of Łowicz, a Polish folk art.

## Principles

1. Be bold in one place: the night, its light and the star. The UI stays quiet, with translucent ink and thin borders.
2. Motion answers the player: the star glides to the selected item, the combo bounces, a gift flares up in the chimney.
3. There is one planned entrance sequence, on the title screen.
4. Readable hazards matter more than decoration. During flight, red signals danger or damage.
