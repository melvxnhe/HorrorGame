# 14 Text, facts, licences

15 findings: 1 x severity 1, 3 x severity 2, 11 x severity 3. Exact old and new strings are in the JSON.

## Read or looked at completely

- Every Japanese string in the texture and sign generators (`Tools/world/textures`, `station/signs.py`, transit, share, traffic, café), `NAMES.md`, the layout JSON, `Assets/Game/Content/*.json`, rail names and announcements, bus stops and timetable strings.
- The finished textures: all café sheets, all 25 street signs, road marks, fill signs, vending machines, pole plates, building sign atlases, transit and station signs, the day map. No mirrored text and no Chinese glyph forms.
- Every English string in the C# UI code and content, and all `m_text` values of the scenes and prefabs.
- `CREDITS.md` against the asset folders, the credits page, the build script, and the file lists of 4 delivered archives.
- Hard rule 5: no Fears to Fathom name, line, episode title or font in code, content, scenes or prefabs, only comments that cite the report's numbers. Phone apps, menu texts and notices are our own wording.

## Not checked, or only partly

- **H22 stays open.** This was a careful proof-read, but not by a native speaker. The name searches for よたか珈琲店 / 喫茶よたか and ゆうづつ交通 found no match, but the search tool returns links only; Tabelog, Google Maps and the app stores still need a look by hand. Same for the other invented shop names (about 12 searched, one hit: 石田印房).
- The taxi tariff (500 yen / 1,027 m, 100 yen / 213 m) could not be confirmed from an official table. It is the 2026 tariff in a 2025 story, a documented choice.
- Whether 本町's main street still carries the number 国道122号 next to the bypass: the city documents I opened do not say.
- `> 終電` on the departure board (`DepartureBoard.cs:95`) is understandable; boards may show 最終 instead. Not proven, so not a finding.
- EmojiOne's artwork terms; the spoken quality of the generated voice lines.

## Good, leave alone

- Bus facts (termini, 180 / 178 yen, weekdays only, 7 trips), Tobu station numbers and kilometres, holiday list, 15 August 2025 = Friday.
- Speed and stop signs, taxi roof and dash words, priority seat and no-rush posters, stop buttons, the Obon notice, 運賃のご案内, permits, romaji YUZUTSU KOTSU, the scooter quiz rules.
- Fonts all OFL, textures and models all CC0, no NC or ND file found. The English is consistently British and has no spelling errors.
- よたか also has an old second meaning (a street prostitute in Edo); the café design names the bird and よだかの星 as the source, which is how readers will take it today.

## Tests that are missing

- Every author of a CC BY row in `CREDITS.md` appears on the credits page; the licence files exist next to a built game.
- No text shown to the player contains "placeholder".
- Weekdays printed on papers agree with `IwCalendar`; kana and romaji of each station agree.
- Every asset folder is named in `CREDITS.md`; no shop name is used on two buildings.
- Date labels with a clock past 24:00.
