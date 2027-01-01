"""日本株を話す YouTube チャンネルの、過去の動画の題名と公開時刻だけを集める（手動のみ・研究の材料）。

YouTube Data API v3（GitHub の Secrets の鍵）を使う。出力は成果物（yt-titles.csv.gz）だけ＝サイトにもリポジトリにも置かない。
使う単位は MAX_UNITS まで（毎朝の要約と同じ鍵なので、1日の枠 10,000 を食いつぶさない）。"""
import csv
import gzip
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/"
MAX_UNITS = 6000
QUERIES = [
    "日本株 注目銘柄", "個別株 解説", "株 テンバガー", "小型株 投資", "決算 解説 株", "株 デイトレード",
    "株 ストップ高", "高配当株 おすすめ", "株主優待 投資", "成長株 投資", "株式投資 銘柄分析", "明日の株 銘柄",
    "中小型株 決算", "IPO 株 解説", "株 スイングトレード 銘柄", "割安株 バリュー投資",
]
_used = 0


def call(path, cost, **q):
    """API を1回呼ぶ。枠を越える時と、見つからない時は None を返す（鍵は画面に出さない）。"""
    global _used
    if _used + cost > MAX_UNITS:
        return None
    _used += cost
    url = API + path + "?" + urllib.parse.urlencode({**q, "key": os.environ["YOUTUBE_API_KEY"]})
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404):
                print("HTTP", e.code, path)
                return None
            time.sleep(2 ** i)
        except OSError:
            time.sleep(2 ** i)
    return None


def find_channels():
    """言葉ごとに、チャンネルの検索と動画の検索の両方から集める。"""
    found = {}
    for word in QUERIES:
        for kind in ("channel", "video"):
            d = call("search", 100, part="snippet", q=word, type=kind, maxResults=50,
                     regionCode="JP", relevanceLanguage="ja")
            for x in (d or {}).get("items", []):
                s = x["snippet"]
                found.setdefault(s["channelId"], [s.get("channelTitle", ""), 0])[1] += 1
    return sorted(found.items(), key=lambda z: -z[1][1])


def uploads(cid, pages):
    """アップロードの一覧（UC… → UU…）を新しい順に読む。"""
    token = None
    for _ in range(pages):
        q = {"pageToken": token} if token else {}
        d = call("playlistItems", 1, part="snippet,contentDetails", playlistId="UU" + cid[2:], maxResults=50, **q)
        if not d:
            return
        for x in d.get("items", []):
            yield (x["contentDetails"].get("videoPublishedAt", ""), x["contentDetails"].get("videoId", ""),
                   x["snippet"].get("title", ""))
        token = d.get("nextPageToken")
        if not token:
            return


def main():
    chans = find_channels()
    print("チャンネル", len(chans), "・使った単位", _used)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["channel", "name", "hits", "published", "video", "title"])
    n = 0
    for cid, (name, hits) in chans:
        for pub, vid, title in uploads(cid, 60):
            w.writerow([cid, name, hits, pub, vid, title])
            n += 1
    with open("yt-titles.csv.gz", "wb") as f:
        f.write(gzip.compress(buf.getvalue().encode("utf-8")))
    print("動画", n, "・使った単位", _used)
    if n == 0:
        raise SystemExit("1本も取れなかった")


if __name__ == "__main__":
    main()
