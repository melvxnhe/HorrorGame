# r1f: the player's eye while walking (F5 shops, F6 flats and offices, F9 far town, F10 café, F11 stations)

Pictures: `/home/user/bq/out/r1f/<series>/`. Cameras: `/home/user/bq/out/r1f/<series>.json` (x, y, z, yaw, pitch, fov; `bldg_lab.py --same-as=`). Status: in work, points are added after every series.

## F5 shops and store

**F5-1 (high)** The sign on the only door of the snack bar スナック夕霧 is written in mirror writing: 「関係者以外立入禁止」 reads from right to left with every character turned round, like an ambulance's bonnet.
Building `b_origin_cream3`, day. Picture `s1/cream3_c_day.png` (also `s1/cream3_b_day.png`). Camera: `s1.json`, `cream3_c`. Proof: the same sticker on the shed door beside the convenience store reads correctly (`s1/store_side_day.png`): the notice is painted into the picture of the whole leaf and `entrances.py` (`doorset`: `flip = kind != "shop" and r.random() < 0.5`, then `door_uv(kind, flip)`) turns that picture round for every second steel door, so about half of all steel service doors of shops, sheds and the store's back are mirror-written. And the text is wrong for the place: this is the customers' door of a bar and says "staff only".
Repair: give the sticker its own quad with unmirrored UV on both hinge sides (check every door of that kit in the town); on the bar's door put 「会員制」 or the bar's own name plate instead.

**F5-2 (middle)** The noodle shop sells no noodles of its own sign: outside stands 「中華そば つけめん 餃子」 (ramen, tsukemen, gyoza), but the strip of menu slips over the counter lists もりそば, 天ざる, かつ丼, 焼魚, 瓶ビール (a buckwheat soba shop), not one ramen; and the same eleven slips run three times one after another, so 「焼魚」 and 「きつね」 hang there in red again and again.
Building `b_p2nw_02` 麺処 かねこ, day. Pictures `s1/ramen_a_day.png`, `s1/ramen_b_day.png`. Cause: `shop_textures.py` line 693, one list of 11 words tiled. Repair: an own strip for this shop (ラーメン, チャーシューメン, つけめん, 餃子, ライス, ビール, with prices), as wide as the wall, no tiling. The photograph of any ramen counter shows prices on every slip.

