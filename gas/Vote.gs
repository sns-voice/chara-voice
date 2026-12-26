/**
 * タダカヨちゃんの声 投票：裏側（Google Apps Script）
 * Googleスプレッドシートの「拡張機能」→「Apps Script」に貼って使います。
 * 投票すると、そのスプレッドシートの「投票」シートに1行ずつ入ります。
 * 「集計」シートには、声ごとの票数が自動で出ます。
 */
var CHOICES = ['A', 'B', 'C', 'D', 'どれも違う'];

function doGet() { return out({ ok: true, app: 'tadakayo-vote', version: 1 }); }

function doPost(e) {
  var r;
  try { r = JSON.parse(e.postData.contents); } catch (err) { return out({ ok: false, error: '送られた内容が読めませんでした。' }); }
  var id = String(r.id || ''), choice = String(r.choice || ''), reason = String(r.reason || '').trim().slice(0, 300);
  if (CHOICES.indexOf(choice) < 0 || !/^[a-z0-9]{8,40}$/.test(id)) return out({ ok: false, error: '声を1つ選んでください。' });
  if (/^[=+\-@]/.test(reason)) reason = '　' + reason;   // 数式として動かないようにする
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return out({ ok: false, error: '混み合っています。もう一度押してください。' });
  try {
    var s = sheets(), n = s.getLastRow(), row = n + 1;
    if (n > 1) {
      var ids = s.getRange(2, 4, n - 1, 1).getValues();
      for (var i = 0; i < ids.length; i++) if (ids[i][0] === id) { row = i + 2; break; }   // 同じ端末からは、選び直しになる
    }
    s.getRange(row, 1, 1, 4).setValues([[new Date(), choice, reason, id]]);
    SpreadsheetApp.flush();
  } finally { lock.releaseLock(); }
  return out({ ok: true });
}

/** シートがなければ作る */
function sheets() {
  var b = SpreadsheetApp.getActiveSpreadsheet(), s = b.getSheetByName('投票');
  if (!s) {
    s = b.insertSheet('投票');
    s.getRange('D:D').setNumberFormat('@');
    s.getRange(1, 1, 1, 4).setValues([['日時', '選んだ声', '理由', '端末の番号（だれかは分かりません）']]);
    s.setFrozenRows(1);
  }
  if (!b.getSheetByName('集計')) {
    var t = b.insertSheet('集計');
    t.getRange(1, 1, 1, 2).setValues([['声', '票数']]);
    CHOICES.forEach(function (c, i) {
      t.getRange(i + 2, 1).setValue(c);
      t.getRange(i + 2, 2).setFormula("=COUNTIF('投票'!B:B,A" + (i + 2) + ')');
    });
  }
  return s;
}

function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
