# Nocny lot: kierunek wizualny

## Temat
Wigilia widziana z sań: nocne, uśpione światy, ciepłe okna i pierwsza gwiazdka,
od której w polskiej tradycji zaczyna się kolacja wigilijna. Gwiazdka jest motywem
przewodnim: waluta w grze, kursor w menu i najjaśniejszy punkt na niebie w każdej nocy.

## Kolor (tokeny w `nocny_lot/config.py`)
| Token | Hex | Rola |
|---|---|---|
| Atrament nocy | `#0E1430` | tło paneli, cienie UI |
| Granat zmierzchu | `#1F2A5C` | powierzchnie drugiego planu |
| Księżycowy śnieg | `#E8EEFF` | tekst, śnieg |
| Złoto gwiazdki | `#FFC94A` | akcent: cele, gwiazdki, zaznaczenie |
| Czerwień wycinanki | `#E8364F` | zagrożenie, serca, Krampus |
| Zieleń jodły | `#2FBF8F` | sukces, zorza |

Każda noc ma własną paletę nieba i mgły (`art/palette.py`), a UI zostaje stałe.

## Typografia
- **Bahnschrift** (DIN): liczby, tytuły, HUD. Techniczna i szybka, dobrze się czyta w ruchu.
- **Segoe UI**: opisy i podpowiedzi.
- Zdania pisane normalnie (sentence case), bez etykiet wersalikami.

## Układ
- Menu wyrównane do lewej, w dolnej części ekranu. Za nim widać prawdziwy lot (silnik gry w trybie demo).
- HUD w czterech narożnikach, środek ekranu zostaje dla celownika i kominów.
- Mapa nocy pokazana jako trasa lotu, z węzłami w formie rozet inspirowanych łowickimi wycinankami.

## Zasady
1. Odwagę wydajemy w jednym miejscu: noc, światło i gwiazdka. UI ma być ciche, czyli półprzezroczysty atrament i cienkie krawędzie.
2. Ruch odpowiada na akcję gracza: gwiazdka płynie do wybranej opcji, combo podskakuje, prezent rozbłyska w kominie.
3. Jedna zaplanowana sekwencja wejścia, na ekranie tytułowym.
4. Czytelność zagrożeń jest ważniejsza od ozdób: czerwień oznacza tylko niebezpieczeństwo.
