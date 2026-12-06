# Nocny lot

Świąteczna gra 2.5D w Pythonie. Lecisz saniami nad uśpionymi miastami w Wigilię,
celujesz prezentami w kominy domów, które czekają, omijasz wieże, drony i pioruny,
a w ostatniej nocy gonisz Krampusa.

## Uruchomienie

```bash
py -3.14 -m pip install -r requirements.txt
py -3.14 main.py
```

Działa też na Pythonie 3.12 i 3.13. Grafika i dźwięk powstają w kodzie, więc gra nie potrzebuje
żadnych plików z zasobami. Przy pierwszym uruchomieniu muzyka generuje się ok. 3 s,
potem wczytuje się z pamięci podręcznej w `%APPDATA%\NocnyLot\audio_cache`.

## Sterowanie

| Akcja | Klawiatura | Mysz |
|---|---|---|
| Lot | W A S D albo strzałki | |
| Rzut prezentem | Spacja | lewy przycisk (w punkt pod kursorem) |
| Śnieżka | F | prawy przycisk (w kierunku kursora) |
| Przyspieszenie | Shift | |
| Widok z pierwszej osoby / zza sań | V | |
| Pauza | Esc | |
| Pełny ekran | F11 | |

## Rozgrywka

- **6 nocy** z własnymi paletami, zagrożeniami i rosnącą trudnością, plus tryb **Bez końca**.
- **Namierzanie**: celownik sam łapie pobliski czekający komin (złote klamry), a prezent leci prosto do niego.
  Wciśnięcie chwilę za wcześnie czeka na namierzenie, mysz łapie komin kliknięciem w jego okolicę,
  strzałka wskazuje najbliższy dom. Celny rzut bez poprawek daje bonus „Idealnie!”.
- **Seria**: trafienia bez pudła podnoszą mnożnik punktów aż do ×5.
- **Warsztat elfów**: gwiazdki z lotu kupują ulepszenia (serca, worek, renifery, naprowadzanie, magnes, śnieżki).
- **Ocena**: 1–3 gwiazdki za noc. Zapis gry trafia do `%APPDATA%\NocnyLot\save.json`.

## Technologia

- **pygame-ce** w trybie `SCALED`: klatka jest liczona w 1280×720, a renderer SDL rysuje ją przez
  **Direct3D 11** (`SDL_RENDER_DRIVER=direct3d11`) i skaluje do okna lub pełnego ekranu.
- **Pseudo-3D (2.5D)**: płaskie sprite'y rzutowane perspektywą (kamera otworkowa), z mgłą wtopioną
  w zapamiętane skale. Nie ma tu modeli 3D.
- **numpy**: poświaty, zorza, synteza muzyki i efektów.

## Struktura

```
nocny_lot/
  app.py          okno, ładowanie, pętla gry
  config.py       stałe: ekran, kamera, fizyka, tokeny designu
  core/           kamera, wejście, sprite'y z cache skal, cząsteczki, czcionki, sceny, zapis
  art/            proceduralna grafika: domy, wieże, postacie, przedmioty, niebo i ziemia
  audio/          syntezator, kompozycje (kolędy z domeny publicznej), zarządca dźwięku
  world/          definicje nocy, obiekty, generator trasy, pogoda, logika świata, rysowanie sceny
  gameplay/       sanie, balistyka rzutu, wynik i combo, ulepszenia
  ui/             widżety (panele, menu, toast), HUD
  scenes/         tytuł, mapa nocy, lot, wyniki, warsztat, ustawienia, sterowanie
docs/DESIGN.md    kierunek wizualny i tokeny
tests/            testy logiki gry (bez okna)
```

## Rozwój

```bash
py -3.14 -m pip install -e ".[dev]"
py -3.14 -m pytest -q
py -3.14 -m ruff check .
```

Zależności i konfiguracja narzędzi są w `pyproject.toml`. Sekretów (kluczy, tokenów) gra nie używa;
pliki `.env` są w `.gitignore`, żeby przypadkiem nie trafiły do repozytorium.

Wydajność: klatka jest liczona na CPU, więc najdroższe jest skalowanie i blit sprite'ów.
Skale są zapamiętywane (`core/sprites.py`), puste brzegi sprite'ów obcinane przy wczytaniu,
a poświaty mają limit pamięci (`core/glow.py`). Licznik FPS włączysz w Ustawieniach.

## Muzyka

Melodie pochodzą z utworów w domenie publicznej: „Cicha noc” (F. X. Gruber),
„Szczedryk / Carol of the Bells” (M. Leontowycz) i „Jingle Bells” (J. L. Pierpont).
Aranżacje są generowane w kodzie.
