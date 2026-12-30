# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| [tools/latin.py](../tools/latin.py) | Original hand-drawn row masks for this project | Project licence | yes | Printable ASCII in text windows and name entry | 2bpp outline, 16 rows, proportional advances or fixed 9px cells |

The build reads legacy digits, symbols and kana from the player's verified disc. No font dump is distributed. The marker rebuild retains whole lead pages that fit after inserting ASCII, with a separate layout for the executable's small fixed font. Review glyph coverage again when the final translation and keyboard are available.
