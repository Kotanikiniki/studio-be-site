# KV 映像（調査ボード）の作り方

トップの KV `assets/video/kv.mp4` は、この中のスクリプトで Blender から書き出しています。
`_source` フォルダは GitHub Pages では公開されません（`_` で始まるため）。

1. 地図テクスチャを焼く（陸・国境・各国の塗り。3分ほど）

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P bake_map.py -- countries50.geojson tex 8192
```

2. 心霊写真を描く（各国「遠い」「近づいた」の 2 枚。数十秒）

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P photos.py -- photos
```

3. 映像を連番で書き出す（1280×720・1280 フレーム。40 分ほど）

```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P board.py -- tex anim anim "" 1280 1 1280
```

確認用の静止画だけなら `still 90,500` のようにフレーム番号を渡します。

4. mp4 にまとめる

```bash
ffmpeg -framerate 25 -i anim/f_%04d.jpg -c:v libx264 -crf 27 -preset slow -pix_fmt yuv420p -movflags +faststart -an ../../assets/video/kv.mp4
```

- 国の順番と 1 国 6.4 秒は `board.py` の `TARGETS` / `SEG` と、`assets/js/main.js` の `LEGENDS` / `SEG` で揃えてあります。片方だけ変えるとずれます。
- 地図データ: Natural Earth 1:50m Admin 0 Countries（パブリックドメイン）
- 仕掛け: `board.py` の `SWAP`（消灯のあと写真の中のものが近づく国）と `SHADOW`（誰かの影が光を横切る国）。
  `SWAP` の瞬間は `main.js` の `SCARE` と揃えてあり、そこで画面が一瞬ネガ反転します。
