"""인스타(neob121014) 성과 → social.js 의 SOCIAL.ig

메타 공식 통로(읽기 전용 시스템 사용자 토큰, 만료 없음 — GitHub Secrets INSTAGRAM_ACCESS_TOKEN)로 읽는다. 비용 없음.
  - 프로필: 팔로워·팔로잉·게시물 수 → history 에 오늘 날짜 한 줄
  - 일별(한국 날짜 기준, 최근 30일): 도달·조회·참여 계정·반응 → daily
  - 일별 새 팔로워(메타 기준 날짜, 최근 30일) → daily 마지막 칸
  - 최근 게시물 30개: 조회·도달·좋아요·댓글·저장·공유 → posts

사용: python collector/instagram.py  (다른 계정으로 바꾸려면 CLAUDE.md '계정 연결')
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import common as sd

IG_ID = "17841469706907257"
API = "https://graph.facebook.com/v23.0/"
KST = timezone(timedelta(hours=9))
DAYS = 30
POSTS = 30
TYPE = {"REELS": "릴스", "CAROUSEL_ALBUM": "여러 장", "IMAGE": "사진", "VIDEO": "영상"}


def get(path, **params):
    params["access_token"] = TOKEN
    url = API + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
        raise RuntimeError(f"{path}: {msg}") from None


def total(path, metrics, since, until):
    r = get(path, metric=metrics, period="day", metric_type="total_value",
            since=int(since.timestamp()), until=int(until.timestamp()))
    return {m["name"]: m["total_value"]["value"] for m in r["data"]}


def first_line(caption):
    for line in (caption or "").splitlines():
        line = line.strip().strip('"“”')
        if line:
            return line[:60] + ("…" if len(line) > 60 else "")
    return "(글 없음)"


def main():
    data = sd.load()
    ig = data.setdefault("ig", {})
    now = datetime.now(KST)
    today = now.date()

    p = get(IG_ID, fields="username,name,followers_count,follows_count,media_count")
    ig.update(account=p["username"], name=p["name"], url=f"https://www.instagram.com/{p['username']}/")
    ig["history"] = sd.put_row(ig.get("history", []), [today.isoformat(), p["followers_count"], p["follows_count"], p["media_count"]])

    # 새 팔로워 (메타는 미국 서부 날짜로 끊음 → end_time 하루 전 날짜로 기록)
    newf = {}
    r = get(f"{IG_ID}/insights", metric="follower_count", period="day",
            since=int((now - timedelta(days=DAYS - 1)).timestamp()), until=int(now.timestamp()))
    for v in r["data"][0]["values"]:
        d = (datetime.fromisoformat(v["end_time"]) - timedelta(days=1)).date().isoformat()
        newf[d] = v["value"]

    # 한국 날짜 하루씩: 도달·조회·참여 계정·반응 (오늘은 진행 중이라 어제까지)
    daily = {r[0]: r for r in ig.get("daily", [])}
    for i in range(DAYS, 0, -1):
        d = today - timedelta(days=i)
        start = datetime(d.year, d.month, d.day, tzinfo=KST)
        t = total(f"{IG_ID}/insights", "reach,views,accounts_engaged,total_interactions", start, start + timedelta(days=1))
        daily[d.isoformat()] = [d.isoformat(), t.get("reach", 0), t.get("views", 0), t.get("accounts_engaged", 0),
                                t.get("total_interactions", 0), newf.get(d.isoformat())]
    ig["daily"] = [daily[k] for k in sorted(daily)]

    # 최근 게시물
    posts = []
    media = get(f"{IG_ID}/media", fields="id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink",
                limit=POSTS)["data"]
    for m in media:
        try:
            ins = {x["name"]: x["values"][0]["value"] for x in
                   get(f"{m['id']}/insights", metric="views,reach,saved,shares")["data"]}
        except RuntimeError as e:
            print("인사이트 못 읽음:", e, file=sys.stderr)
            ins = {}
        ts = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(KST)
        kind = "REELS" if m["media_product_type"] == "REELS" else m["media_type"]
        posts.append({"date": ts.strftime("%Y-%m-%d %H:%M"), "type": TYPE.get(kind, kind), "title": first_line(m.get("caption")),
                      "url": m["permalink"], "views": ins.get("views"), "reach": ins.get("reach"),
                      "likes": m.get("like_count"), "comments": m.get("comments_count"),
                      "saved": ins.get("saved"), "shares": ins.get("shares")})
    ig["posts"] = posts
    ig["updated"] = now.strftime("%Y-%m-%d %H:%M")
    sd.save(data)
    print(f"인스타 갱신 {ig['updated']} · 팔로워 {p['followers_count']:,} · 일별 {len(ig['daily'])}일 · 게시물 {len(posts)}개")


if __name__ == "__main__":
    TOKEN = sd.env("INSTAGRAM_ACCESS_TOKEN")
    main()
