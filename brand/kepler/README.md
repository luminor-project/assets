# Kepler logo

A capital "K" on the Luminor logo's tile. The K is the glyph of [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk), the face luminorliving.com sets its text and headings in, at weight 800 (ExtraBold), the site's heading weight. It is drawn as an outline, not as live text, so it needs no font. At 16 px the gap between the arms stays open, so 800 needed no fallback to 700.

Hanken Grotesk is © 2021 The Hanken Grotesk Project Authors, under the [SIL Open Font License 1.1](https://openfontlicense.org), which allows using its outlines in a logo. The outline comes from version 3.013 as Google Fonts serves it; `../glyph.py` reads it from the font file.

| File | For |
| --- | --- |
| `kepler.svg` | the logo, on light or neutral backgrounds |
| `kepler-dark.svg` | on dark backgrounds: the same tile with a thin outline, and the dark-theme signal colour |
| `kepler-mark.svg` | the K alone, transparent, on light backgrounds |
| `kepler-mark-dark.svg` | the K alone, transparent, on dark backgrounds |
| `png/kepler-<size>.png` | the logo, transparent corners |
| `png/kepler-on-light-<size>.png` | the logo on the light page colour |
| `png/kepler-dark-on-dark-<size>.png` | the dark version on the dark page colour |
| `png/kepler-mark-<size>.png` | the K alone, transparent |

The PNGs come in 32, 64, 128, 256, 512 and 1024 px. The tile and the colours are the Luminor logo's (see [`../luminor/README.md`](../luminor/README.md)).

## How the K sits in the tile

The K is 18 units tall in the 32-unit tile, about the height of the Luminor mark, from y 7 to 25. Its bounds are centred, at x 8.23 to 23.77. The glyph's three contours (the stem and two arms) overlap and fill as one shape.

[`../preview.png`](../preview.png) shows both logos at 16, 32 and 64 px, on a light and a dark page.

## Rebuild

`python3 ../build.py` writes these files, the Luminor files and the preview. To read the outline again, run `python3 ../glyph.py HankenGrotesk-ExtraBold.ttf K` and copy its contours into `K_800` in `build.py`.
