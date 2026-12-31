# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| [tools/latin.py](../tools/latin.py) | Original hand-drawn row masks for this project | Project licence | yes | Printable ASCII in text windows and name entry | 2bpp outline, 16 rows, proportional advances or fixed 9px cells |
| [tools/gfx_games.py](../tools/gfx_games.py) (`TINY`) | Original hand-drawn row masks for this project | Project licence | yes, as drawn pixels | Graphics: tiny labels (skip and save hints, card buttons, shirt name tag) | 6 rows of capitals plus one for descenders, only the letters used |
| `fonts/LiberationSerif-Bold.ttf`, `LiberationSans-Bold.ttf` | github.com/liberationfonts/liberation-fonts 2.1.5 | SIL OFL 1.1, `fonts/LICENSE-Liberation.txt` | yes, as drawn pixels | Graphics: cards (serif), menus and captions (sans) | condensed to fit |
| `fonts/LiberationSansNarrow-Bold.ttf` | github.com/liberationfonts/liberation-sans-narrow 1.07.5 | GPL v2 with the font exception, `fonts/LICENSE-LiberationNarrow.txt` | yes, as drawn pixels | Graphics: narrow labels; FMV movie subtitles (`tools/subs.py`) | condensed to fit (graphics); 16px 2bpp outlined bitmaps (FMV subtitles) |
| `fonts/KaushanScript-Regular.ttf` | Google Fonts | SIL OFL 1.1, `fonts/kaushanscript-OFL.txt` | yes, as drawn pixels | Graphics: brush script | condensed to fit |
| `fonts/Knewave-Regular.ttf` | Google Fonts | SIL OFL 1.1, `fonts/knewave-OFL.txt` | yes, as drawn pixels | Graphics: heavy brush shouts | condensed to fit |
| `fonts/PermanentMarker-Regular.ttf` | github.com/google/fonts apache/permanentmarker | Apache 2.0, `fonts/PermanentMarker-LICENSE.txt` | yes, as drawn pixels | Graphics: rough brush | condensed to fit |
| `fonts/LilitaOne-Regular.ttf` | Google Fonts | SIL OFL 1.1, `fonts/OFL-lilitaone.txt` | yes, as drawn pixels | Graphics: rounded comic titles | condensed to fit |
| `fonts/PatrickHand-Regular.ttf` | github.com/google/fonts ofl/patrickhand | SIL OFL 1.1, `fonts/OFL-PatrickHand.txt` | yes, as drawn pixels | Graphics: handwriting | condensed to fit |
| `fonts/Anton-Regular.ttf` | github.com/google/fonts ofl/anton | SIL OFL 1.1, `fonts/Anton-OFL.txt` | yes, as drawn pixels | Graphics: poster headlines | condensed to fit |

The build reads legacy digits, symbols and kana from the player's verified disc. No font dump is distributed. The marker rebuild retains whole lead pages that fit after inserting ASCII, with a separate layout for the executable's small fixed font. Review glyph coverage again when the final translation and keyboard are available.
