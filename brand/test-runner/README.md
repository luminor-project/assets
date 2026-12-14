# Test runner logo

"TR" for the test runner's GitHub App, in the style of the Kepler K: the capital T and R of [Hanken Grotesk](https://github.com/marcologous/hanken-grotesk) ExtraBold (800), drawn as outlines from the same font file as the K (version 3.013, Google Fonts; SIL Open Font License 1.1). The letters are in the signal colour `#D9922B`, on a square `#122E2B` tile.

| File | For |
| --- | --- |
| `png/test-runner-full-bleed-512.png` | the GitHub App's logo (GitHub asks for a PNG, ideally 512 px or more, at most 1 MB) |
| `png/test-runner-full-bleed-200.png`, `-1024.png` | the same at 200 and 1024 px |
| `test-runner-full-bleed.svg` | the same as a vector |

[`preview.png`](preview.png) shows it at 32, 64 and 200 px, on a light and a dark page.

## How it is made

- **Full-bleed:** GitHub crops and rounds an app's logo itself, so the tile has no corners of its own.
- **Inside the safe zone:** the letters stay within a circle of 40% of the size around the centre, as the K's app icon does. They are 13 units tall in the 32-unit tile, the largest whole number that fits; `build.py` checks it.
- **Spacing:** the font kerns nothing between T and R, so the R starts at the T's advance. The pair is centred by its bounds.
- **Outlines:** the R has curves and a counter. The SVG keeps the font's quadratic curves, and the PNGs fill the outline by the nonzero rule, as the font does.

Rebuild with `python3 ../build.py`. Only the app's owner can upload the logo to the GitHub App's settings.
