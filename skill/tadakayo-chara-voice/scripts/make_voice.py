#!/usr/bin/env python3
"""タダカヨのキャラクターの声で mp3 を作る（声メーカーと同じ裏側を使う）。
Python 3 の標準ライブラリだけで動く。"""
from concurrent.futures import ThreadPoolExecutor
import argparse, base64, json, re, sys, time, unicodedata, urllib.request, urllib.error

SKILL_VERSION = "1.2.3"
SITE = "https://sns-voice.github.io/chara-voice/"
API = "https://script.google.com/macros/s/AKfycbz_ETF4Js44X7-TV_bln2pQTNEugBGCjUtuvExPWF6TpO2eaH6mQ8AUihLTO-2P9U0XPQ/exec"
MAX_CHARS, MAX_SENTENCES = 400, 30   # 裏側が1回に受け付ける量（長い原稿は自動で分けて頼む）
READINGS = [("ICT", "アイシーティー"), ("ＩＣＴ", "アイシーティー"), ("MCS", "エムシーエス"), ("ＭＣＳ", "エムシーエス"),
            ("FAX", "ファックス"), ("ＦＡＸ", "ファックス"), ("PC", "ピーシー"), ("ＰＣ", "ピーシー"), ("AI", "エーアイ"), ("ＡＩ", "エーアイ")]

CHARACTERS = [{"id": "tadakayo", "name": "タダカヨちゃん", "ready": True}]

def get_json(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url + "?t=" + str(int(time.time())), headers={"Cache-Control": "no-cache"}), timeout=10) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None

def refresh():
    """自動更新：最新の読み方の辞書を読み、スキルに新しい版があれば知らせる。つながらなければ手元のまま動く。"""
    global READINGS, CHARACTERS
    j = get_json(SITE + "readings.json")
    if j and j.get("readings"):
        READINGS = [tuple(x) for x in j["readings"]]
    c = get_json(SITE + "characters.json")
    if isinstance(c, list) and c:
        CHARACTERS = c
    v = get_json(SITE + "skill/version.json")
    if v and v.get("version") and v["version"] != SKILL_VERSION:
        print(f"【お知らせ】タダカヨ キャラ声スキルに新しい版（{v['version']}）があります。"
              f"今の版は {SKILL_VERSION} です。こちらから入れ直してください：{v.get('zip', SITE + 'about.html')}")

def find_character(name):
    """名前（タダカヨちゃん）でも id（tadakayo）でも選べる。"""
    for c in CHARACTERS:
        if name in (c["id"], c["name"]):
            if not c.get("ready"):
                sys.exit(f"{c['name']}の声は、まだ準備中です。")
            return c
    sys.exit(f"「{name}」というキャラクターはいません。使えるのは：" + "、".join(c["name"] for c in CHARACTERS if c.get("ready")))

def fix_readings(t):
    # MAIL の中の AI のように、別の英単語の一部になっているところは直さない
    az = "A-Za-zＡ-Ｚａ-ｚ"
    for a, b in READINGS:
        guard = re.search(f"[{az}]", a)
        pat = f"(?<![{az}]){re.escape(a)}(?![{az}])" if guard else re.escape(a)
        t = re.sub(pat, lambda _: b, t)
    return t

def split_sentences(t):
    parts = [s.replace("\n", "").strip() for s in re.split(r"(?<=[。！？!?\n])", t.replace("\r", ""))]
    out = []
    for s in filter(None, parts):
        if out and len(re.sub(r"[。！？!?、\s]", "", s)) < 4:
            out[-1] += s
        else:
            out.append(s)
    return out

def tidy(t):
    """原稿から、読まなくてよいものを外す（絵文字・見出しや箇条書きの記号・URL・時間の目印など）。"""
    t = re.sub(r"(は、?)[ 　]*https?://[\x21-\x7e]+[ 　]*$", r"\1ホームページへ", t.replace("\r", ""), flags=re.M)
    t = re.sub(r"[ 　]*https?://[\x21-\x7e]+[ 　]*(?=[をにへではのか])", "ホームページ", t)
    t = re.sub(r"https?://[\x21-\x7e]+", "", t)
    t = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3♪♫]", "", t)
    out = []
    for l in t.split("\n"):
        l = l.strip()
        if re.match(r"#{1,6}\s", l) or re.fullmatch(r"[*_\s]*【[^】]*】[*_\s]*", l):
            continue
        if re.fullmatch(r"[-*_=―ー─━]{2,}", l) or re.fullmatch(r"[（(［\[][^）)］\]]*[）)］\]]", l):
            continue
        l = re.sub(r"^(>\s*|[-*+]\s+|[・●○■□◆◇▼▶►※]\s*|[①-⑳]\s*|\d{1,2}[.．)）]\s+)+", "", l)
        l = re.sub(r"\*\*|__|`", "", l)
        l = re.sub(r"^([（(［\[]\d{1,2}[:：]\d{2}(\s*[-–〜~～]\s*\d{1,2}[:：]\d{2})?[）)］\]]\s*|\d{1,2}[:：]\d{2}\s*[-–〜~～]\s*\d{1,2}[:：]\d{2}(\s+|$)|\d{1,2}[:：]\d{2}\s+)", "", l)
        l = re.sub(r"^(ナレーション|ナレーター|セリフ|タダカヨちゃん|マナブくん)\s*[：:]\s*", "", l)
        l = re.sub(r"\s*(→|⇒)\s*", "、", re.sub(r"[【】]", "", re.sub(r"【([^】]*)】(?=.)", r"\1、", l))).strip()
        if l and not re.search(r"[。！？!?、」』]$", l):
            l += "。"
        if l:
            out.append(l)
    return "\n".join(out)

def calm(t):
    """「！」は声が跳ね上がるので「。」として読ませる。"""
    t = re.sub(r"[！!]*[？?][！!？?]*", "？", t)
    return re.sub(r"。{2,}", "。", re.sub(r"[！!]+", "。", t))

def pair_sentences(sentences, limit=60):
    """短い文は2文ずつ続けて読ませる（長くつなげると途中で声が低くなる）。"""
    out, paired = [], False
    for s in sentences:
        if out and not paired and len(out[-1]) + len(s) <= limit:
            out[-1] += s; paired = True
        else:
            out.append(s); paired = False
    return out

def chunks(sentences):
    """裏側の上限に収まるように分ける。1文が長すぎるときは「、」で切る。"""
    flat = []
    for s in sentences:
        while len(s) > MAX_CHARS:
            cut = s.rfind("、", 0, MAX_CHARS)
            cut = cut + 1 if cut > 0 else MAX_CHARS
            flat.append(s[:cut]); s = s[cut:]
        if s:
            flat.append(s)
    group, n = [], 0
    for s in flat:
        if group and (n + len(s) > MAX_CHARS or len(group) >= MAX_SENTENCES):
            yield group; group, n = [], 0
        group.append(s); n += len(s)
    if group:
        yield group

def strip_id3(b):
    if b[:3] == b"ID3" and len(b) > 10:
        size = (b[6] & 0x7F) << 21 | (b[7] & 0x7F) << 14 | (b[8] & 0x7F) << 7 | (b[9] & 0x7F)
        return b[10 + size:]
    return b

def call(sentences, passcode, character):
    body = json.dumps({"sentences": sentences, "passcode": passcode, "character": character}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "text/plain;charset=utf-8"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                res = json.loads(r.read().decode())
        except urllib.error.URLError as e:
            sys.exit(f"つながりませんでした（{e}）。この環境から script.google.com につなげない可能性があります。")
        except ValueError:
            sys.exit("うまくいきませんでした（返事が読めませんでした）。少し待ってから、もう一度ためしてください。")
        if res.get("ok"):
            return base64.b64decode(res["audio"])
        msg = res.get("error", "うまくいきませんでした。")
        if "混み合" in msg and attempt < 2:
            time.sleep(30); continue
        sys.exit(msg)

def main():
    ap = argparse.ArgumentParser(description="タダカヨのキャラクターの声で mp3 を作る")
    ap.add_argument("--passcode", help="管理者から聞いた合言葉")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--text", help="読ませるセリフ")
    g.add_argument("--file", help="読ませる原稿のテキストファイル（UTF-8）")
    ap.add_argument("--out", help="保存するファイル名（省くとキャラクターの名前になる）")
    ap.add_argument("--character", default="tadakayo", help="キャラクターの名前か id")
    ap.add_argument("--list", action="store_true", help="使えるキャラクターを表示する")
    a = ap.parse_args()
    refresh()
    if a.list:
        for c in CHARACTERS:
            print(c["name"] + ("" if c.get("ready") else "（準備中）"))
        return
    if not a.passcode or (a.text is None and a.file is None):
        ap.error("--passcode と、--text か --file が必要です")
    chara = find_character(a.character)
    out = a.out or chara["name"] + ".mp3"
    text = a.text if a.text is not None else open(a.file, encoding="utf-8").read()
    sentences = split_sentences(calm(fix_readings(tidy(text))))
    if not sentences:
        sys.exit("セリフを入れてください。")
    passcode = unicodedata.normalize("NFKC", a.passcode).strip()
    groups = list(chunks(pair_sentences(sentences)))
    print(f"作っています…（{len(groups)}回に分けて頼みます）", file=sys.stderr)
    with ThreadPoolExecutor(3) as ex:   # 速くするため、最大3つまで同時に頼む
        audio = list(ex.map(lambda g: call(g, passcode, chara["id"]), groups))
    parts = [b if i == 0 else strip_id3(b) for i, b in enumerate(audio)]
    with open(out, "wb") as f:
        f.write(b"".join(parts))
    print(f"できました：{out}（{len(sentences)}文）")

if __name__ == "__main__":
    main()
