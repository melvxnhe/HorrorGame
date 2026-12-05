# Could not be read (T1, 2026-12-05)

| Host / URL | HTTP | Symptom | Notes |
|---|---|---|---|
| https://www.reddit.com/r/FearsToFathom/about.json | 403 | JSON API refused | HTML page read (links.csv P020) |
| https://fearstofathom.fandom.com/wiki/Fears_to_Fathom_Wiki | 403 | refused | found via search |
| https://fearstofathom.fandom.com/wiki/Fears_to_Fathom:_Home_Alone | 403 | refused | found via search |
| https://en.everybodywiki.com/Fears_To_Fathom_-_Home_Alone | 403 | refused | found via search |
| https://www.mobygames.com/game/fears-to-fathom-home-alone/credits/ | 403 | refused | credits page |
| https://dotesports.com/indies/news/fears-to-fathom-woodbury-getaway-voice-actors-full-cast-list | 403 | refused | search snippet only: Woodbury cast mostly streamers; Berleezy voiced Jeffery in Carson House. Not read; treat as unverified |
| https://www.imdb.com/find/?q=fears%20to%20fathom | 202 | empty response | no content |
| https://x.com/rayll_studios | 404 | not found at this URL | developer social handle not confirmed; not retried |
| https://twitter.com/rayll_studios | 404 | not found at this URL | as above |
| https://rayll.itch.io/ (first request) | 429 | rate limited | retried later, 200 (see P018) |

Not attempted: Discord, Instagram, TikTok, YouTube channel pages (not opened); Fears to Fathom Bandcamp or composer pages (search returned none).

Not done / open
- Voice actor credits: search snippets name streamers only; no readable full cast list.
- Composer Nathan Hall: only Wikipedia (P017) names the composer; no second source found.
- Mic mechanic history: Steam threads (P015) noted, not opened.

## Added by T2 (2026-12-05)

| Host / URL | HTTP | Symptom | Notes |
|---|---|---|---|
| steamcommunity.com discussions search, Ep5 board, q=audio | 429 | Rate limit after ~25 requests at 2.5 s spacing | Sweep stopped as instructed. Ep5 q=sound, voice, music, volume and the whole Ep6 board not searched. After a pause (~20 min) 9 thread pages were read at 4 s spacing without further 429 |
| https://www.sportskeeda.com/esports/news-rayll-creating-fears-fathom-series | 200 | AWS WAF "Human Verification" page instead of article | Not circumvented; interview content unread |
| https://dotesports.com/indies/news/fears-to-fathom-woodbury-getaway-voice-actors-full-cast-list | 403 | refused again | Cast list only via search snippet (streamers: LilyPichu, CaseOh, ImDontai, Berleezy); unverified |
| https://pro.imdb.com/title/tt32221191/details | 202 | empty body | Woodbury cast only via search snippet; unverified |
| https://lr.sudovanilla.org/r/FearsToFathom/comments/1fpeyq2/ (Reddit mirror, thread "ambient track from Woodbury" and "official soundtrack" mention) | 404 | not found | Reddit thread title seen only in a search result; content unread |
| https://itch.io/post/10398703, /post/8377569, rayll.itch.io/fears-to-fathom/devlog, /comments?after=111, ?after=118, ?after=1082, ?before=425 | 429 | itch.io rate limit | Not retried more than once; Ep1 devlog index unread (one post read via its own URL) |
| https://rayll.itch.io/fears-to-fathom (first request) | 429 | rate limit | read after a 30 s pause |

Also not found at all (searched 2026-12-05): any Fears to Fathom soundtrack release on Spotify, Bandcamp or YouTube Music; any Behind The Voice Actors page; any free demo for Episodes 2-6 (Steam pages have no demo button; itch pages are paid downloads).
