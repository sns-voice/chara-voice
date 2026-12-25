/**
 * タダカヨちゃんの声メーカー：裏側（Google Apps Script）
 * 画面は GitHub Pages にあり、ここは「Fish Audio に頼むだけ」の係です。
 * 画面の見た目・読み方の辞書・文の区切り方は GitHub 側で直せるので、
 * ふだんの更新でこのコードを貼り直す必要はありません。
 *
 * スクリプト プロパティに次の3つを入れて使います。
 *   FISH_API_KEY … Fish Audio のAPIキー（だれにも見えません）
 *   PASSCODE     … メンバーに伝える合言葉
 *   VOICE_ID     … タダカヨちゃんの声のID
 * キャラクターを増やすときは、プロパティを足すだけです（このコードは直しません）。
 *   VOICE_ID_MANABU … マナブくんの声のID（characters.json の id を大文字にしたもの）
 */

var MAX_CHARS = 400;      // 1回に作れる合計の文字数
var MAX_SENTENCES = 30;   // 1回に作れる文の数
var FISH_MODEL = 's3-pro-free';

function doGet() {
  return json({ ok: true, app: 'tadakayo-voice', version: 3 });
}

function doPost(e) {
  var req;
  try { req = JSON.parse(e.postData.contents); } catch (err) { return json({ ok: false, error: '送られた内容が読めませんでした。' }); }
  return json(makeVoice(req.sentences, req.passcode, req.character));
}

function makeVoice(sentences, passcode, character) {
  var p = PropertiesService.getScriptProperties();
  var key = p.getProperty('FISH_API_KEY'), pass = p.getProperty('PASSCODE'), ch = String(character || 'tadakayo');
  var voice = /^[a-z0-9_]{1,30}$/.test(ch) ? p.getProperty(ch === 'tadakayo' ? 'VOICE_ID' : 'VOICE_ID_' + ch.toUpperCase()) : null;
  if (!key || !pass) return { ok: false, error: 'アプリの設定が終わっていません（管理者に連絡してください）。' };
  if (String(passcode || '').trim() !== pass) return { ok: false, error: '合言葉がちがいます。', code: 'passcode' };
  if (!voice) return { ok: false, error: 'このキャラクターの声は、まだ準備中です。', code: 'voice' };

  if (!Array.isArray(sentences)) return { ok: false, error: 'セリフを入れてください。' };
  sentences = sentences.map(function (s) { return String(s).trim(); }).filter(String);
  var total = sentences.join('').length;
  if (!sentences.length) return { ok: false, error: 'セリフを入れてください。' };
  if (total > MAX_CHARS || sentences.length > MAX_SENTENCES) return { ok: false, error: '長すぎます。' + MAX_CHARS + '文字までにしてください。' };

  var res = UrlFetchApp.fetchAll(sentences.map(function (s) {
    return {
      url: 'https://api.fish.audio/v1/tts', method: 'post', contentType: 'application/json',
      headers: { 'Authorization': 'Bearer ' + key, 'model': FISH_MODEL },
      // latency: 'normal' … これがないと、3秒のところに「プチッ」という音が入ることがある
      payload: JSON.stringify({ text: s, reference_id: voice, format: 'mp3', normalize: true, latency: 'normal' }),
      muteHttpExceptions: true
    };
  }));
  var bytes = [];
  for (var i = 0; i < res.length; i++) {
    var code = res[i].getResponseCode();
    if (code !== 200) {
      console.error('Fish Audio error ' + code + ': ' + res[i].getContentText().slice(0, 300));
      return { ok: false, code: 'fish' + code, error:
        code === 429 ? '混み合っています。少し待ってから、もう一度押してください。' :
        code === 401 || code === 403 ? 'アプリのキーが使えなくなっています（管理者に連絡してください）。' :
        code === 402 ? '無料の読み上げが使えなくなっています（管理者に連絡してください）。' :
        '声を作れませんでした（エラー ' + code + '）。もう一度押してみてください。' };
    }
    var part = res[i].getContent();
    bytes = bytes.concat(i === 0 ? part : stripId3(part));
  }
  return { ok: true, audio: Utilities.base64Encode(bytes) };
}

/** mp3の先頭のID3タグを取り除く（2つ目以降の文をつなぐため） */
function stripId3(b) {
  if (b.length > 10 && b[0] === 0x49 && b[1] === 0x44 && b[2] === 0x33) {
    var size = ((b[6] & 0x7f) << 21) | ((b[7] & 0x7f) << 14) | ((b[8] & 0x7f) << 7) | (b[9] & 0x7f);
    return b.slice(10 + size);
  }
  return b;
}

function json(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
