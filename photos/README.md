# Photos of the relevés

52 photos taken by Markus Döring in summer 1999 that show a relevé, or may show one. Fifty are scanned colour slides. The other two are taken from his
thesis, because no slide was found for them.

- [`photos.csv`](photos.csv): one row per photo, with its origin, licence, size, checksum, and the caption if the thesis printed it
- [`plots.csv`](plots.csv): one row per photo and relevé, with the certainty and the reason

The [website](https://mdoering.github.io/data-pontaurus/sites/) shows all of them, sorted by mountain. The data package links the same photos in `media` and `event-media`, at addresses like
`https://mdoering.github.io/data-pontaurus/photos/Dia_00326.jpg`.

## How sure the matches are

The project database has film and picture numbers for 49 relevés, but the scans do not show these numbers. The match was made in December 2026 from
the captions in the thesis, the site data and main species of the relevés, and the order of the slides in their box. The order alone is weak
evidence, as some slides are not in film order.

| Certainty | Meaning | Photos | Relevés |
|---|---|---|---|
| `high` | caption, site data or species point to this relevé | 13 | 9 |
| `medium` | it fits, but so may another relevé, or it rests partly on the order | 19 | 25 |
| `low` | one of several possible relevés | 20 | 15 |

Photos and relevés are counted once, at their best level. Several relevés can share one picture, as they did in the field notes. Relevés M24, M64 to M67, M105
and M141 have a picture number but no photo here.

## Columns that need care

- `place_in_library`, `date_in_library`: estimates made when the slides were scanned, from their order and look. They are not evidence for a match.
- `taken`: the day of the relevé where the match is sure, otherwise only 1999.
- `film`, `picture`: the numbers of the relevé in the project database, not numbers read from the slide.
- `thesis_photo`, `thesis_page`, `thesis_caption`: the same photo in the thesis, with its printed page and caption (German).

## Files

The scans are the original files, 3350 × 2250 pixels and unchanged, here and on the website. Only the overview page uses smaller previews. The date inside them, 23 May 1999, is a placeholder and not the day the photo was taken;
use `taken` instead. The two photos from the thesis are as they are in its PDF, 425 × 283 pixels. Slides with recognisable people were left out.

Licence: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Markus Döring. `thesis-4-5.jpg` and `thesis-4-9.jpg` are in the public domain, like the thesis.
