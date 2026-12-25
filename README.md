# タダカヨ キャラ声メーカー

セリフを入れると、タダカヨちゃん（タダカヨのキャラクター）の声のmp3ができるWebアプリです。
声は実在しない架空の声で、Fish Audio に非公開で保存してあります。

## しくみ

```
GitHub Pages（このリポジトリ）           Google Apps Script（gas/Code.gs）
 画面・読み方の辞書・文の区切り   ──→   APIキーを隠して Fish Audio に頼む
                               ←──   mp3 を返す
```

- 画面（`index.html`）、読み方の辞書（`readings.json`）、文の区切り方はこのリポジトリで直せます。push すれば反映されます
- Fish Audio のAPIキーは Google Apps Script のスクリプト プロパティにだけ置きます。**このリポジトリには置きません**

## ファイル

| ファイル | 中身 |
|---|---|
| `index.html` | メンバーが使う画面 |
| `config.js` | 裏側（Google Apps Script のウェブアプリ）のURL |
| `gas/Code.gs` | 裏側のプログラム。Google Apps Script に貼る |

## 裏側の設置（最初の1回だけ）

1. https://script.google.com で新しいプロジェクトを作り、`gas/Code.gs` の中身を貼って保存
2. プロジェクトの設定 → スクリプト プロパティに次の3つを入れる
   - `FISH_API_KEY`：Fish Audio のAPIキー
   - `PASSCODE`：メンバーに伝える合言葉
   - `VOICE_ID`：Fish Audio に保存したタダカヨちゃんの声のID
3. デプロイ → 新しいデプロイ → ウェブアプリ（実行ユーザー：自分、アクセス：全員）
4. 出てきたウェブアプリのURLを `config.js` の `window.TADAKAYO_API` に入れる


## 更新するとき（版の番号）
- 画面・紹介ページを直したら、`version.json`・`index.html` の `APP_VERSION`・`about.html` の `PAGE_VERSION` を同じ新しい番号にする（開いている画面が自動で新しくなる）
- 読み方の辞書は `readings.json`（声メーカーとスキルの両方が読む）
- スキルを直したら、`skill/version.json` と `make_voice.py` の `SKILL_VERSION` を上げて、ZIPを作り直す（古いスキルを使っている人に「新しい版があります」と出る）

## キャラクターを増やすとき（例：マナブくん）
1. Fish Audio に声を保存して、声のIDを控える
2. Google のスクリプト プロパティに `VOICE_ID_MANABU` を足して、声のIDを入れる（コードの貼り直し・デプロイは不要）
3. `characters.json` のそのキャラクターの `ready` を `true` にする（声メーカーとスキルの両方で使えるようになる。スキルのZIPの作り直しは不要）
