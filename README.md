# Studio B.E. — Black Elephant / 公式サイト

ビルド不要の静的サイトです。`index.html` をダブルクリックすれば、そのまま開けます。

```
黒像舎サイト制作/
├─ index.html      トップ（HERO / ABOUT / WORKS / NEWS / CONTACT）
├─ works.html      公開作品一覧
├─ news.html       お知らせ一覧
├─ about.html      Studio B.E. について + スタジオ概要
├─ contact.html    お問い合わせ / スポンサー・協賛フォーム
├─ README.md       このファイル
└─ assets/
   ├─ css/style.css
   ├─ js/data.js   ← 作品・ニュース・連絡先はここだけ編集
   ├─ js/main.js   ← 演出（グリッチ、グレイン、ローダーなど）
   └─ img/         ロゴ・マスコット・サムネイル
```

## 更新のしかた

**`assets/js/data.js` だけ**を編集すれば、全ページに反映されます。

### 作品を追加する

`WORKS` の配列に、いちばん上（新しい順）に追記します。

```js
{
  id: 'sakuhin-id',                       // 半角英数の識別子（重複しなければ何でも可）
  title: '作品名',
  titleEn: 'SAKUHINMEI',                  // 見出し下に出る欧文
  year: '2026',
  genre: '探索ホラー',
  platform: 'PC (Windows)',
  status: 'released',                     // released=公開中 / development=開発中 / planned=構想中
  thumb: 'assets/img/works/xxx.jpg',      // 画像なしにするなら null
  url: 'https://...',                     // 配布先。null ならリンクなし
  tags: ['短編', '30分', 'フリー'],
  excerpt: 'カードに出る短い紹介文。'
}
```

- サムネイルは **16:9**（例 1600×900px）で `assets/img/works/` に置いてください。
- 現在登録されているのは『ヨバレ』1作のみです。作品が1件のときは自動で横長のフィーチャー表示になります。

### ニュースを追加する

`NEWS` の配列のいちばん上に追記します。

```js
{
  date: '2026-08-10',        // YYYY-MM-DD（表示は 2026.08.10 に自動整形）
  category: 'RELEASE',       // RELEASE / UPDATE / EVENT / MEDIA / INFO
  title: 'タイトル',
  url: null,                 // 外部記事に飛ばすなら URL
  body: '一覧ページに出る本文。'
}
```

### 連絡先・SNS

`CONTACT` を編集してください。現在の設定は以下です。

- メール … `info@blackelephantstudio.com`
- X … [@kokuzousha](https://x.com/kokuzousha)

Steam ストアページなどを増やす場合は `links` に `{ label, handle, url }` を追記してください。

### 実況・配信を紹介する（STREAMS）

`STREAMS` に動画を追加すると、トップに **STREAMS（実況・配信）** セクションが出ます。
**空の `[]` のままなら、そのセクションごと自動で非表示**になります（セクション番号も 01, 02… と自動で振り直されます）。

```js
{
  title: '【ヨバレ】灰谷村で名前を呼ばれた',
  channel: '〇〇チャンネル',
  url: 'https://www.youtube.com/watch?v=XXXXXXXXXXX',
  thumb: null,          // YouTube の URL なら自動でサムネイルを取得します
  date: '2026-09-01',
  work: 'ヨバレ'
}
```

YouTube 以外（Twitch / ニコニコ等）は `thumb` に画像パスを指定してください。

### お問い合わせフォーム（Formspree）

送信先は `data.js` の `FORMS` で管理しています。

```js
const FORMS = {
  general: 'https://formspree.io/f/xaewjalqg',   // 一般のお問い合わせ
  sponsor: ''                                    // 空なら general に届きます
};
```

- 「お問い合わせ」と「スポンサー・協賛」の2タブが1つの送信先を共有しています。
  届くメールの件名が **【Studio B.E.】お問い合わせ** / **【Studio B.E.】スポンサー・協賛のご相談** で分かれるので見分けられます。
- 受信箱を完全に分けたい場合は Formspree でもう1つフォームを作り、その URL を `sponsor` に入れてください。
- `contact.html#sponsor` を開くと、最初からスポンサータブが選択された状態になります。
- スパム対策としてハニーポット（`_gotcha`）を仕込んであります。
- **最初の1通は Formspree の確認メールが届きます。**実際に自分で1回送信して、受信できるか確かめてください。

## 公開するとき

このフォルダの中身をそのままアップロードすれば動きます（Netlify / Vercel / GitHub Pages / レンタルサーバー等）。
GitHub Pages なら、リポジトリに push して Pages を有効にするだけです。

`og:image` などの相対パスはそのままで動きますが、SNS シェア用に絶対 URL にしたい場合は各 HTML の
`<meta property="og:image" content="assets/img/og.png">` をドメイン付きに書き換えてください。

## デザインの覚え書き

| 項目 | 値 |
| --- | --- |
| 背景 | `#08080a`（ほぼ黒） |
| 文字 | `#eae7e0`（生成りの白） |
| アクセント | `#e60012`（血の赤） |
| 見出し・和文 | Shippori Mincho B1 |
| 本文 | Noto Sans JP |
| 欧文ラベル | Saira Semi Condensed |
| 数字・小ラベル | DotGothic16（ドット） |

フォントは Google Fonts から読み込んでいます（オフラインでも代替フォントで崩れずに表示されます）。

## 演出の一覧（`assets/js/main.js`）

- **ローダー** … 傷口を縫合していく円グラフィック。100% で閃光 → 上下に裂けて開く
- **マスコットのグリッチ** … canvas で RGB を分離し、数秒おきに断裂・色ズレ（マウスを乗せても発動）
- **フィルムグレイン / 走査線 / ビネット** … 画面全体に常時
- **不定期のフリッカー** … 7〜17秒おきに画面が一瞬ちらつく
- **文字スクランブル** … 見出しの欧文が復号されるように出現
- **マーキー** … スクロール速度に反応して加速
- **カスタムカーソル** … 赤いリング（リンク上で拡大）
- **ページ遷移** … 黒い幕が下から上がってから遷移
- **フォーム** … ページ遷移せずに送信し、その場で結果を表示（fetch + Formspree JSON API）

`prefers-reduced-motion: reduce` を設定している環境では、これらのアニメーションはすべて自動で無効になります。

## CSS / JS を更新したとき
スマホ（特に LINE などのアプリ内ブラウザ）は古いファイルを覚えていることがあるので、
各 HTML の `style.css?v=…` `data.js?v=…` `main.js?v=…` の数字を新しくしてください（日時など何でもOK）。
