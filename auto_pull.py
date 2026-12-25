# -*- coding: utf-8 -*-
"""auto_pull.py — 手元（ローカル）のフォルダを GitHub の最新にそろえる。2026-09-26 新設。

オーナー指示「研究はとても大事なことなので作ってください」。手元の Claude Code の起動時に自動で動く
（`python auto_pull.py --install-hook` で1回だけ設定する）。手元のフォルダ専用＝クラウドや Actions では動かない。

なぜ要るか:
  このリポジトリは GitHub 側（routine・Actions・クラウドの Claude）が毎日直接書き換える＝手元は放っておくと必ず遅れる。
  2026-09-26 に、手元が 9/1 から25日分（約580件）遅れていたこと、手元の作業（9/23〜24 の CLAUDE.md など。
  MY_TRADING_RULES.md は3か月）が送られないまま埋もれていたことが見つかった。遅れたまま送ると巻き戻し事故になる。

何をするか（API は使わない＝GitHub の ZIP を1回取るだけ。_reconcile.py は件数が多いと API が応答しなくなった）:
  ・手元で書き換えていないファイル → GitHub の最新にする（新しいファイルは作る・GitHub で消えたものは控えへ移す）
  ・手元で書き換えたファイル → 触らない。「手元だけ変更＝送ればよい」「両方で変更＝統合が必要」を見分けて知らせる
    （両方で変更には「手元にしか無い行」の数を添える＝0 なら中身は GitHub 側に全部ある見込み）
    ただし手元の版が「前回そろえた版より新しい、GitHub に一度あった版」と1バイトも違わなければ、手元では書き換えて
    いない（遅れているだけ）＝控えを残して最新にする。照合だけは API を使う（該当ファイルの数件だけ・できなければ従来どおり知らせる）
    （統合に使えるよう、GitHub 側の版を _auto_pull_conflicts\\ に置く）
  ・GitHub 側で作るデータ（SYNC 禁忌＝signals-log.json など）→ 研究に使うので常に最新にする。
    手元で書き換えていたら、置き換える前に _pull_backup\\ へ控えを残す（手元からは送れないファイルなので失うものは控えだけ）
  ・_cloud_ledger.txt（クラウドが公開した記事の台帳。check_site_consistency.py が読む）を最新にする
  ・絶対に触らない: research\\ ／ 先頭が _ のファイル ／ sync_to_github.py（GitHub 側はスタブ）／ mw.py ／
    .sync-cache.json ／ .claude\\settings.local.json ／ 非公開研究の台帳（DOCTRINE.md など）
    ただし mw.py は GitHub の版と違えば知らせ、GitHub 側の版を _auto_pull_conflicts\\mw.py に置く（2026-12-11・書き換えはしない）

「手元で書き換えたか」の判定（時刻では決めない＝CLAUDE.md「時刻の新しさは正しさではない」）:
  前回そろえたときの GitHub の版の指紋を _auto_pull_state.json に覚えておき、いまの手元の指紋と比べる。
  初回だけは下の BOOT（2026-09-26 に手元を一括でそろえた時点以降に GitHub に存在した版の指紋）で判定する。

使い方（プロジェクトのフォルダで）:
  python auto_pull.py                    取り込む（結果を表示・全件は _auto_pull_report.txt）
  python auto_pull.py --dry-run          下見だけ（何も書き換えない）
  python auto_pull.py --install-hook     手元の Claude Code の起動時に自動で動くよう設定（.claude\\settings.local.json）
  python auto_pull.py --uninstall-hook   その設定を外す
  python auto_pull.py --help             この使い方を出すだけ（取り込みはしない。知らない指定も取り込まずに止まる）
  （--hook は起動時の自動実行用＝短い要約だけを出す。前回の取り込みから60分以内なら取得を省く）
"""
import ast
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import tokenize
import urllib.parse
import urllib.request
import zipfile

ZIP_URL = "https://codeload.github.com/invest-ai-info/marketwatch-ai/zip/refs/heads/main"
COMMITS_API = "https://api.github.com/repos/invest-ai-info/marketwatch-ai/commits"
RAW_URL = "https://raw.githubusercontent.com/invest-ai-info/marketwatch-ai/"
HERE = os.path.dirname(os.path.abspath(__file__))
HOOK_MIN_INTERVAL_MIN = 60
KEEP_BACKUPS = 15
SHOW_MAX = 15
# 「両方で変更」のとき、手元の版が GitHub に一度あった版かを照合する上限（API は1ファイル1回・中身は raw で取る）
HISTORY_COMMITS = 30      # 1ファイルで遡るコミット数
HISTORY_MAX_FILES = 10    # 1回の取り込みで照合するファイル数（認証なしの API は1時間60回まで）
HISTORY_BUDGET_SEC = 60   # 照合に使う時間の上限（起動時の自動実行は180秒で打ち切られる）
KNOWN_FLAGS = {"--hook", "--dry-run", "--install-hook", "--uninstall-hook"}
# 絶対に触らない（パス）
NEVER = {"sync_to_github.py", "mw.py", ".sync-cache.json", ".claude/settings.local.json"}
# 非公開研究の台帳（SYNC 禁忌に載っているが GitHub 側の生成物ではない＝「常に最新にする」の対象から外す）
LOCAL_ONLY_NAMES = {"DOCTRINE.md", "DOCTRINE_ARCHIVE.md", "hypothesis_queue.md", "hypothesis_queue_archive.md"}
# 2026-09-26 に手元を一括でそろえた時点以降に GitHub に存在した版の指紋（blob sha 先頭16桁）。初回の判定だけに使う。
BOOT = set("""
010d22e9fd0b5913 0111361cd000ce22 01a685336ca60eb2 02088b22900b8b7a 02654745ec9356cb
030f4d601ccbd08f 03edbab479c057c4 04bafbe1eaf9e046 0768aa96f924cf93 0a68ac283dbb3e0d
0b3608595d79063b 0c29bf5c0a4d844b 0d02dd3c0bcb3fde 0ecc5bb3b299de4a 0ffccee49ca92e8d
1037ac04b59e0ccd 11ebe355b48c638a 1370340e43c7d03a 137b012d65ea22b3 141ac991cb6ed6ca
146ddaa7d25adbe5 1569e36d96cb8492 18df6adcf938ae26 1a1f44fb5ede21b0 1c2d22414c636e37
1f832255debebaaa 289ce3a54772401e 2e636b7eb8df9b5c 2ebbdda5a78a2d48 30a2ca8d1910c60a
369180fcd179413b 3bebb4305a41a437 3e46cd7ef25053c2 3fbb8b02516046c6 48e77e41f3d0b592
4905387b3e59498a 4c1649274c8348c8 4c7ed4b72a1dd387 551b06dbcc9eecd2 57e8f70fdef168d6
5b923325e2ddbe6c 5d22981999b6bae7 5d4dd633a3d39497 5d9eb266c1995c30 5f9dd3cb0409b6a5
6390825d8f2d6bd3 67342ff7060e1898 69e6ef76ff9cdab0 6adabc13fe50f5ec 6b22eb2a6e9fbdcf
6dd562332c482f13 6f2511dafb2c4782 706e52870f038b59 7418632bbc8cfb77 750d682fedb0779a
751aa0b141c6e62a 757d64953371153a 7667832b6b8cb368 78963bd753e99407 79ad7e5936e3100c
7daa69adcab4e4d6 7eb8186809310d47 7f2300fe55c814b7 7f5c58eb2352d06d 802b2c18722e3d6d
80dc6757da35ac4a 8144fd4de7527820 8354629dfd08b604 847ee3bdd8614ebd 86818a05a44ad681
8897cb49f0c50c01 89f830f1abec9981 8fb53d626461b1b5 931a09112449114e 942bdf2e46ab76a1
95dfaf041960fc2c 97d5054a3ad9162d 990acf422f5c8153 9979fe883033121f 9a2482de51326ef8
9b7b7f315affa41c 9d83b7986554d80e 9de8e5b93cfbe2d0 9fd7dcbe60cc9375 a0d03b20017d89c1
a16876352b65529f a4087e77725620d0 a423b5ccdb31f7ab a74744e00756f3e7 a7be9df773590e6e
a8f141c283db8436 ad21fdab80b850ff ae203a1c48b66c36 ae64c88c879dac81 af0e04bc11f4b1d9
b2c3f0b1419ae24d b5c4f767db6c5836 b6382ddee372e56e b68086bb739eef37 bb2ded6361ec1927
bb5f627bcc27d0fb bc01033d096a7278 bd346c5740d8a9e1 c061135fc6500244 c13fcf5e45c89616
c22cdd3e2fdcbdcb c51ac65374300328 c53d1308403529af c559bea2f3bf0aca c5fc86c88f07c66c
c85dc43ec401d200 cc3fe05f4f2b387a cde285fc96bc37f6 cf6eb17c012dd96d d01a0a41908da8c4
d02f887b6155858e d26452134aa4d460 d5df4615b6e7ca11 d658baf4f5ce2b62 d84a9870ff7f9f8d
d85f8473c81db148 d8d6e13ce68a292a da382e6d552aa5fd dfbe72b6c23111d1 e03142fccfa18d81
e23de29acef7bbaa e312e29e0d3768ee e39c07844378917f e99029c6aa32166a ea1e7436b39bcfb5
ed91515fea760e9b ef4c872fc15f5b16 f0dca5fde42690c2 f11ad512facd444e f2bed5a9fd77385e
f4ef9862fde5b350 f66574d492842dde f6c633e446b31f1a fbfd705478f03a4a fc60452f22d9ceb1
""".split())


def blob_sha(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


def file_sha(p):
    try:
        with open(p, "rb") as f:
            return blob_sha(f.read())
    except OSError:
        return None


def lf_sha(p):
    try:
        with open(p, "rb") as f:
            b = f.read()
    except OSError:
        return None
    lf = b.replace(b"\r\n", b"\n")
    return blob_sha(lf) if lf != b else None


def local_only_lines(p, rb):
    """手元にあって GitHub 側の版に無い行の数（空行・前後の空白・改行コードは無視）。手元で消した行は数えない。
    2026-10-09: 手元から送ったあとにクラウドも同じファイルを直すと、中身は GitHub に全部あるのに「両方で変更」と出る
    （PILLAR_PREREG.md など3件が5日残り、古い登録簿のままテストが落ちた）。0 か否かで、置き換えてよいかがすぐ分かる。"""
    try:
        with open(p, "rb") as f:
            lb = f.read()
    except OSError:
        return None

    def lines(b):
        return {ln.strip() for ln in b.decode("utf-8", "replace").replace("\r\n", "\n").split("\n")}
    remote = lines(rb)
    return sum(1 for ln in lines(lb) if ln and ln not in remote)


def remote_only_lines(p, rb):
    """GitHub 側の版にあって手元に無い行の数（local_only_lines の逆向き・数え方は同じ）。"""
    try:
        with open(p, "rb") as f:
            lb = f.read()
    except OSError:
        return None

    def lines(b):
        return {ln.strip() for ln in b.decode("utf-8", "replace").replace("\r\n", "\n").split("\n")}
    local = lines(lb)
    return sum(1 for ln in lines(rb) if ln and ln not in local)


def mw_notice(root, rb, dry, conflict_dir):
    """2026-12-11: mw.py は書き換えない決まり（NEVER）のため、クラウドで直した mw.py（`TESTS_REMINDER`）が手元に届かず、
    手元でだけ tests/test_run_all.py が落ちていた（手元からの報告）。書き換えはしないまま、違えば知らせて GitHub 側の版を
    _auto_pull_conflicts/mw.py に置く＝人が見比べて合わせる。同じ（改行コードだけの違いを含む）なら何も言わない。"""
    p = lpath(root, "mw.py")
    R = blob_sha(rb)
    if not os.path.isfile(p) or R in (file_sha(p), lf_sha(p)):
        return []
    mine, theirs = local_only_lines(p, rb), remote_only_lines(p, rb)
    if theirs and not mine:
        how = "GitHub 側だけ新しい（手元にしか無い行 0）→ GitHub 側の版に置き換えてよい"
    elif mine and not theirs:
        how = "手元だけ変更（GitHub にしか無い行 0）→ `python mw.py sync` で送ればよい"
    elif mine and theirs:
        how = "両方で変更＝統合してから送る（--force で押し切らない）"
    else:
        how = "行の並び・空白・空行だけの違い → GitHub 側の版に置き換えてよい"
    where = ""
    if not dry:
        os.makedirs(conflict_dir, exist_ok=True)
        with open(os.path.join(conflict_dir, "mw.py"), "wb") as f:
            f.write(rb)
        where = "・GitHub 側の版: _auto_pull_conflicts/mw.py"
    return [f"⚠️ mw.py が GitHub の版と違う（auto_pull は mw.py を書き換えない決まり＝クラウドで直した分は自動では届かない）:",
            f"  - mw.py … {how}（GitHub にしか無い行 {theirs}・手元にしか無い行 {mine}{where}）"]


def github_token(root):
    """手元の設定ファイルの github_token（あれば API の上限が1時間5000回になる）。無ければ認証なしで呼ぶ。"""
    for name in ("market-news-config.json.json", "market-news-config.json"):
        try:
            with open(os.path.join(root, name), encoding="utf-8") as f:
                tok = json.load(f).get("github_token")
            if tok:
                return tok
        except (OSError, ValueError, AttributeError):
            pass
    return os.environ.get("GITHUB_TOKEN") or None


AHEAD = ("", "")   # match_past_version の答え: 手元のほうが、取ってきた ZIP より新しい


def past_versions(root, rel):
    """GitHub の main で rel を変えたコミットを新しい順にたどり、(短いコミット, 日時, その版の指紋) を順に返す。
    通信できなければ例外。呼ぶ側は見つかった時点で止める（中身は必要な分だけ取る）。"""
    headers = {"User-Agent": "mw-auto-pull", "Accept": "application/vnd.github+json"}
    tok = github_token(root)
    if tok:
        headers["Authorization"] = f"token {tok}"
    q = urllib.parse.urlencode({"path": rel, "sha": "main", "per_page": HISTORY_COMMITS})
    with urllib.request.urlopen(urllib.request.Request(f"{COMMITS_API}?{q}", headers=headers), timeout=20) as r:
        commits = json.load(r)
    for c in commits:
        url = RAW_URL + c["sha"] + "/" + urllib.parse.quote(rel)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "mw-auto-pull"}),
                                    timeout=10) as r:
            body = r.read()
        yield c["sha"][:7], c.get("commit", {}).get("committer", {}).get("date", ""), blob_sha(body)


def match_past_version(root, rel, mine, prev, history, zip_sha=None):
    """手元の版（mine＝指紋の集合）が、前回そろえた版（prev）より新しい GitHub の版のどれかと同じなら
    (短いコミット, 日時) を返す。前回そろえた版まで遡っても無ければ None（それより古い版に戻したのは手元の変更とみなす）。
    手元の版が ZIP の版（zip_sha）より新しいときは AHEAD＝ZIP を取ったあとに手元から送った。置き換えると巻き戻る
    （2026-12-25 に実際に起きた: 送った直後の PILLAR_PREREG.md を、少し前に取った ZIP の古い版で上書きした）。"""
    seen = zip_sha is None
    for short, date, sha in history(root, rel):
        seen = seen or sha == zip_sha
        if sha in mine:
            return (short, date) if seen else AHEAD
        if sha == prev:
            return None
    return None


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def jst(t):
    return t.astimezone(datetime.timezone(datetime.timedelta(hours=9))).strftime("%m/%d %H:%M")


def sync_files_of(src):
    # 2026-12-13: `# "MY_TRADING_RULES.md",` のように外した行まで登録ありと数え、手元専用のファイルを
    # 「送ればよい」と毎回勧めていた＝Python の字句で読み、コメントの中の "..." は数えない
    m = re.search(r"SYNC_FILES\s*=\s*\[(.*?)\n\]", src or "", re.S)
    if not m:
        return []
    try:
        toks = tokenize.generate_tokens(io.StringIO("[" + m.group(1) + "\n]").readline)
        return [ast.literal_eval(t.string) for t in toks if t.type == tokenize.STRING]
    except (tokenize.TokenError, SyntaxError, ValueError):   # 字句で読めない＝行頭が # の行だけ除いて読む
        body = "\n".join(ln for ln in m.group(1).splitlines() if not ln.lstrip().startswith("#"))
        return re.findall(r'"([^"]+)"', body)


def forbidden_of(src):
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SYNC_FORBIDDEN":
            return set(ast.literal_eval(n.value))
    raise RuntimeError("ZIP の check_site_consistency.py から SYNC_FORBIDDEN を読めない")


def is_local_folder(root):
    """手元のフォルダか（本物の sync_to_github.py と mw.py がある）。クラウド・Actions では False。"""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return False
    sp = os.path.join(root, "sync_to_github.py")
    if not (os.path.isfile(sp) and os.path.isfile(os.path.join(root, "mw.py"))):
        return False
    try:
        src = open(sp, encoding="utf-8", errors="replace").read()
    except OSError:
        return False
    return "sync stub for cloud" not in src and os.path.getsize(sp) >= 20000


def load_state(root):
    try:
        with open(os.path.join(root, "_auto_pull_state.json"), encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st.get("files"), dict):
            return st
    except (OSError, ValueError):
        pass
    return {"files": {}, "last_success": None, "commit": None, "notice": []}


def save_state(root, st):
    p = os.path.join(root, "_auto_pull_state.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, p)


def download_zip():
    path = os.path.join(tempfile.gettempdir(), "marketwatch-ai-auto-pull.zip")
    tmp = path + ".part"
    req = urllib.request.Request(ZIP_URL, headers={"User-Agent": "mw-auto-pull"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    zipfile.ZipFile(tmp).close()   # 壊れていないか
    os.replace(tmp, path)
    return path


def lpath(root, rel):
    return os.path.join(root, *rel.split("/"))


def write_bytes(root, rel, data):
    p = lpath(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".pulltmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, p)


def backup(root, bdir, rel):
    src = lpath(root, rel)
    dst = os.path.join(bdir, *rel.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def prune_backups(root):
    base = os.path.join(root, "_pull_backup")
    try:
        dirs = sorted(d for d in os.listdir(base) if d.endswith("-auto"))
    except OSError:
        return
    for d in dirs[:-KEEP_BACKUPS]:
        shutil.rmtree(os.path.join(base, d), ignore_errors=True)


def run(root, zip_path=None, dry=False, hook=False, boot=None, now=None, history=None):
    """戻り値: (終了コード, 表示する行のリスト)。hook=True は要約だけ・60分以内なら取得を省く。
    history は GitHub の過去の版をたどる関数（テストで差し替える。既定は past_versions）。"""
    boot = BOOT if boot is None else boot
    history = history or past_versions
    now = now or now_utc()
    st = load_state(root)
    if hook and st.get("last_success") and not zip_path:
        age = (now - datetime.datetime.fromisoformat(st["last_success"])).total_seconds() / 60
        if 0 <= age < HOOK_MIN_INTERVAL_MIN:
            return 0, tagged(hook, [f"GitHub の最新に取り込み済み（{int(age)}分前・main {st.get('commit') or '?'}）"]
                            + st.get("notice", []))
    try:
        zp = zip_path or download_zip()
        z = zipfile.ZipFile(zp)
    except Exception as e:
        last = st.get("last_success")
        when = jst(datetime.datetime.fromisoformat(last)) if last else "まだ一度も取り込んでいない"
        return 0, tagged(hook, [f"⚠️ GitHub の最新を取得できなかった（{e}）。手元は前回（{when}）の状態のまま。",
                                "   送る（mw sync）前に、必ずもう一度 `python auto_pull.py` を実行すること。"])
    names = [n for n in z.namelist() if not n.endswith("/")]
    pre = names[0].split("/")[0] + "/"
    remote = {n[len(pre):]: n for n in names if n.startswith(pre)}
    commit = (z.comment or b"").decode("ascii", "replace")[:7] or "?"
    forbidden = forbidden_of(z.read(remote["check_site_consistency.py"]).decode("utf-8"))
    stub = sync_files_of(z.read(remote["sync_to_github.py"]).decode("utf-8", "replace")) \
        if "sync_to_github.py" in remote else []
    try:
        local_sync = set(sync_files_of(open(lpath(root, "sync_to_github.py"), encoding="utf-8").read()))
    except (OSError, UnicodeDecodeError):
        local_sync = set()

    def untouchable(rel):
        base = rel.rsplit("/", 1)[-1]
        return (rel in NEVER or base.startswith("_") or rel.startswith("research/")
                or base in LOCAL_ONLY_NAMES)

    files = dict(st["files"])
    bdir = os.path.join(root, "_pull_backup", now.strftime("%Y%m%d-%H%M%S") + "-auto")
    conflict_dir = os.path.join(root, "_auto_pull_conflicts")
    updated, created, gen_replaced, removed, fails = [], [], [], [], []
    unsent, other_diff, kept_deleted = [], [], []
    caught_up = []                    # GitHub の過去の版のまま（手元では書き換えていない）だった＝最新にした
    hist_left, hist_err = HISTORY_MAX_FILES, None
    hist_until = time.monotonic() + HISTORY_BUDGET_SEC
    same = 0
    if not dry:
        shutil.rmtree(conflict_dir, ignore_errors=True)   # 前回の統合用の控えは、今回の判定で置き直す
    for rel in sorted(remote):
        if untouchable(rel):
            continue
        p = lpath(root, rel)
        rb = z.read(remote[rel])
        R = blob_sha(rb)
        L = file_sha(p)
        prev = files.get(rel)
        if L == R:
            files[rel] = R
            same += 1
            continue
        try:
            if L is None:
                if os.path.exists(p):   # 同名のフォルダなど
                    other_diff.append((rel, "手元に同名のフォルダ"))
                    continue
                if not dry:
                    write_bytes(root, rel, rb)
                files[rel] = R
                created.append(rel)
                continue
            lf = lf_sha(p)   # 改行コード（CRLF）だけの違いは「書き換えていない」とみなす
            untouched = (prev == L) or (prev is None and L[:16] in boot) or (lf is not None and lf in (R, prev))
            if untouched:
                if not dry:
                    write_bytes(root, rel, rb)
                files[rel] = R
                updated.append(rel)
            elif rel.rsplit("/", 1)[-1] in forbidden:
                if not dry:
                    backup(root, bdir, rel)
                    write_bytes(root, rel, rb)
                files[rel] = R
                gen_replaced.append(rel)
            else:
                # 2026-10-09: 手元から送った版（＝GitHub に一度あった版）のまま、クラウドがさらに直すと「両方で変更」と
                # 出ていた（MY_TRADING_RULES.md・SESSION_HANDOFF.md）。手元の版が前回そろえた版より新しい GitHub の版と
                # 1バイトも違わなければ、手元では何も書き換えていない＝控えを残して最新にする（中身は GitHub の履歴にも残る）
                hit = None
                if prev != R and hist_err is None and hist_left > 0 and time.monotonic() < hist_until:
                    hist_left -= 1
                    try:
                        hit = match_past_version(root, rel, {L, lf} - {None}, prev, history, R)
                    except Exception as e:   # 通信できない・上限など＝従来どおり知らせるだけ
                        hist_err = e
                if hit == AHEAD:          # 手元が最新（ZIP が古い）。記録も古い版に戻さない
                    same += 1
                    continue
                if hit:
                    if not dry:
                        backup(root, bdir, rel)
                        write_bytes(root, rel, rb)
                    files[rel] = R
                    caught_up.append((rel, hit))
                    continue
                if prev is None:
                    kind = "手元と GitHub で違う（初回のため、どちらが新しいか判定できない）"
                elif prev != R:
                    kind = "両方で変更＝統合が必要"
                else:
                    kind = "手元だけ変更＝`python mw.py sync` で送ればよい"
                if prev != R:
                    n = local_only_lines(p, rb)
                    if n == 0:
                        kind += "（手元にしか無い行 0＝中身は GitHub 側に全部ある見込み。手元で消した行が無ければ GitHub 版に置き換えてよい）"
                    elif n:
                        kind += f"（手元にしか無い行 {n}）"
                if rel in local_sync:
                    if prev != R and not dry:
                        cp = os.path.join(conflict_dir, *rel.split("/"))
                        os.makedirs(os.path.dirname(cp), exist_ok=True)
                        with open(cp, "wb") as f:
                            f.write(rb)
                        kind += f"（GitHub 側の版: _auto_pull_conflicts/{rel}）"
                    unsent.append((rel, kind))
                else:
                    other_diff.append((rel, kind))
        except OSError as e:
            fails.append(f"{rel}（{e}）")
    # GitHub で消えたファイル（前回そろえた版のまま＝手元で変えていなければ、控えへ移す）
    for rel in sorted(set(files) - set(remote)):
        p = lpath(root, rel)
        L = file_sha(p)
        if L is None:
            files.pop(rel, None)
        elif L == files[rel]:
            if not dry:
                try:
                    dst = os.path.join(bdir, *rel.split("/"))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.move(p, dst)
                except OSError as e:
                    fails.append(f"{rel}（{e}）")
                    continue
            files.pop(rel, None)
            removed.append(rel)
        else:
            kept_deleted.append(rel)
    # クラウドが公開した記事の台帳
    if not dry and len(stub) >= 100:
        with open(lpath(root, "_cloud_ledger.txt"), "w", encoding="utf-8") as f:
            f.write("# クラウドが公開した記事の台帳（GitHub 側 sync_to_github.py スタブの SYNC_FILES）\n"
                    f"# {jst(now)} JST auto_pull.py が書き出し（main {commit}・{len(stub)}本）\n")
            f.write("\n".join(stub) + "\n")

    notice = mw_notice(root, z.read(remote["mw.py"]), dry, conflict_dir) if "mw.py" in remote else []
    if unsent:
        notice.append(f"⚠️ 手元で変更・まだ GitHub に送っていないファイル {len(unsent)} 件（SYNC_FILES）:")
        notice += [f"  - {rel} … {kind}" for rel, kind in unsent[:SHOW_MAX]]
        if len(unsent) > SHOW_MAX:
            notice.append(f"  …ほか {len(unsent) - SHOW_MAX} 件（_auto_pull_report.txt）")
    if kept_deleted:
        notice.append(f"⚠️ GitHub では削除済みだが手元で変更あり（触っていない）: " + ", ".join(kept_deleted[:5]))
    if fails:
        notice.append(f"❌ 書き込みに失敗 {len(fails)} 件（OneDrive の同期中など）→ もう一度 `python auto_pull.py`")
    head = (f"{'（下見）' if dry else ''}GitHub の最新（main {commit}）に手元をそろえ{'る予定' if dry else 'ました'}："
            f"更新 {len(updated)}・新規 {len(created)}・GitHub で削除 {len(removed)}・データ更新 {len(gen_replaced)}"
            f"（同じ {same}）")
    lines = [head] + notice
    if caught_up:
        def when(d):
            return jst(datetime.datetime.fromisoformat(d.replace("Z", "+00:00"))) if d else "?"
        lines.append(f"   GitHub の過去の版のまま（手元では書き換えていない）だったので最新に{'する予定' if dry else 'した'} "
                     f"{len(caught_up)} 件: " + ", ".join(f"{r}（{when(d)} の版 {c}）" for r, (c, d) in caught_up[:5])
                     + (" …" if len(caught_up) > 5 else "")
                     + ("" if dry else f"（置き換える前の手元の版は {os.path.relpath(bdir, root)} に控えた）"))
    if hist_err is not None:
        lines.append(f"   （「両方で変更」が GitHub の過去の版のままかの照合はできなかった: {hist_err}）")
    if gen_replaced and not dry:
        lines.append(f"   GitHub 側で作るデータは、置き換える前の手元の版を {os.path.relpath(bdir, root)} に控えた: "
                     + ", ".join(gen_replaced[:5]) + (" …" if len(gen_replaced) > 5 else ""))
    if other_diff:
        lines.append(f"   ほか、SYNC_FILES 外で手元と違うもの {len(other_diff)} 件（送られないので放置で害なし・触っていない）")
    if not dry:
        st.update(files=files, last_success=now.isoformat(), commit=commit, notice=notice)
        save_state(root, st)
        prune_backups(root)
        rep = [f"# auto_pull の結果（{jst(now)} JST・main {commit}）", ""] + lines + [""]
        rep += [f"更新      {r}" for r in updated] + [f"新規      {r}" for r in created]
        rep += [f"過去の版から更新 {r}（{d} の版 {c}）" for r, (c, d) in caught_up]
        rep += [f"削除      {r}" for r in removed] + [f"データ更新 {r}" for r in gen_replaced]
        rep += [f"未送信    {r} … {k}" for r, k in unsent] + [f"SYNC外の差 {r} … {k}" for r, k in other_diff]
        rep += [f"失敗      {x}" for x in fails]
        with open(lpath(root, "_auto_pull_report.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(rep) + "\n")
    return (1 if fails else 0), tagged(hook, lines)


def tagged(hook, lines):
    return ["[auto_pull] " + l for l in lines] if hook else lines


def install_hook(root, uninstall=False):
    """手元の Claude Code の起動時（startup / resume）に `auto_pull.py --hook` を動かす設定を
    .claude/settings.local.json（このフォルダ専用・GitHub には送らない）に冪等に書く。"""
    sp = os.path.join(root, ".claude", "settings.local.json")
    data = {}
    if os.path.isfile(sp):
        try:
            with open(sp, encoding="utf-8") as f:
                data = json.load(f)
        except ValueError as e:
            return 1, [f"❌ {sp} が JSON として読めない（{e}）→ 何もしない。中身を確認してください"]
        shutil.copy2(sp, sp + ".bak")
    hooks = data.setdefault("hooks", {})
    starts = [g for g in hooks.get("SessionStart", [])
              if not any("auto_pull.py" in (h.get("command") or "") for h in g.get("hooks", []))]
    if not uninstall:
        script = os.path.join(root, "auto_pull.py").replace("\\", "/")
        # Windows では起動時の処理を Git Bash か PowerShell が動かす。
        # ・Python はいつも使っている `python` で呼ぶ（Microsoft Store 版の実体を絶対パスで呼ぶと Git Bash から動かないことがある）
        # ・引用符で始まる行は PowerShell で文法エラーになるので、空白が無ければ囲まない（どちらの殻でも同じ形で動く）
        if " " in script:
            cmd = f'python "{script}" --hook'
            note = "   ⚠️ パスに空白があるため引用符で囲んだ"
        else:
            cmd = f"python {script} --hook"
            note = ""
        starts.append({"matcher": "startup|resume",
                       "hooks": [{"type": "command", "command": cmd, "timeout": 180}]})
    if starts:
        hooks["SessionStart"] = starts
    else:
        hooks.pop("SessionStart", None)
    if not hooks:
        data.pop("hooks", None)
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if uninstall:
        return 0, [f"✅ 起動時の自動取り込みを外した（{sp}）"]
    return 0, [f"✅ 手元の Claude Code の起動時に自動で取り込む設定を書いた（{sp}）",
               f"   動かす命令: {cmd}",
               "   次に Claude Code を起動したときから動く。まず一度 `python auto_pull.py` を手で実行しておくと確実"] + ([note] if note else [])


def usage():
    return "使い方" + __doc__.split("使い方", 1)[1].rstrip()


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    hook = "--hook" in argv
    # 2026-10-09: --help を付けても受け付けずに本体（取り込み）が動いた＝使い方を見るだけのつもりで手元が書き換わる。
    # 使い方の指定と知らない指定は、取り込みの前に止める（どのフォルダでも動く）
    if any(a in ("-h", "--help", "/?") for a in argv):
        print(usage())
        return 0
    unknown = [a for a in argv if a not in KNOWN_FLAGS and not a.lower().endswith(".zip")]
    if unknown:
        print(f"❌ 知らない指定: {' '.join(unknown)}（取り込みはしていない）\n\n{usage()}")
        return 0 if hook else 2
    if not is_local_folder(HERE):
        if not hook:   # 起動時の自動実行では黙って終わる（クラウドのセッションを邪魔しない）
            print("❌ 手元のフォルダ専用（本物の sync_to_github.py と mw.py があるフォルダで実行する）")
        return 0 if hook else 1
    if "--install-hook" in argv or "--uninstall-hook" in argv:
        code, lines = install_hook(HERE, uninstall="--uninstall-hook" in argv)
    else:
        given = [a for a in argv if a.lower().endswith(".zip")]
        code, lines = run(HERE, zip_path=given[0] if given else None, dry="--dry-run" in argv, hook=hook)
        if not hook:
            lines.append("（全件は _auto_pull_report.txt）" if "--dry-run" not in argv else "（下見なので何も書き換えていない）")
    print("\n".join(lines))
    return 0 if hook else code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
