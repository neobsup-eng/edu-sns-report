"""스레드(@neob121014) 성과 → social.js 의 SOCIAL.th

메타 공식 연결 열쇠로 읽는다(threads_token.py가 꺼내 줌). 비용 없음.
  - 팔로워 → history 에 오늘 날짜 한 줄
  - 일별 프로필 방문(최근 60일, 어제까지) → daily
  - 최근 게시물 60개: 조회·좋아요·답글·리포스트·인용·공유 → posts  (남의 글을 리포스트한 것은 통계가 없어 뺌)
열쇠 갱신(60일 수명)은 threads_token.py 가 7일마다 자동으로 한다.

사용: python collector/threads.py
"""
import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import common as sd
import threads_token

API = "https://graph.threads.net/v1.0/"
KST = timezone(timedelta(hours=9))
DAYS = 60
POSTS = 60
METRICS = "views,likes,replies,reposts,quotes,shares"


def get(path, **params):
    params["access_token"] = TOKEN
    url = API + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
        raise RuntimeError(f"{path.split('/')[-1]}: {msg}") from None


def first_line(text):
    for line in (text or "").splitlines():
        line = line.strip().strip('"“”')
        if line:
            return line[:60] + ("…" if len(line) > 60 else "")
    return "(사진·영상만)"


def main():
    data = sd.load()
    th = data.setdefault("th", {})
    now = datetime.now(KST)
    today = now.date()

    me = get("me", fields="username")
    th.update(account=me["username"], url=f"https://www.threads.com/@{me['username']}")
    r = get(f"{UID}/threads_insights", metric="followers_count")
    followers = r["data"][0]["total_value"]["value"]
    th["history"] = sd.put_row(th.get("history", []), [today.isoformat(), followers])

    # 프로필 방문: 메타가 미국 서부 날짜로 끊어 주므로 end_time 하루 전 날짜로 기록 (인스타 새 팔로워와 같은 방식)
    r = get(f"{UID}/threads_insights", metric="views",
            since=int((now - timedelta(days=DAYS)).timestamp()), until=int(now.timestamp()))
    daily = {d[0]: d for d in th.get("daily", [])}
    for v in r["data"][0]["values"]:
        d = (datetime.fromisoformat(v["end_time"]) - timedelta(days=1)).date().isoformat()
        if d < today.isoformat():
            daily[d] = [d, v["value"]]
    rows = [daily[k] for k in sorted(daily)]
    while rows and not rows[0][1]:   # 계정 운영 전(0만 있는 날)은 뺌
        rows.pop(0)
    th["daily"] = rows

    posts, after = [], None
    while len(posts) < POSTS:
        page = get(f"{UID}/threads", fields="id,text,timestamp,permalink,media_type", limit=25, **({"after": after} if after else {}))
        for m in page["data"]:
            if len(posts) >= POSTS:
                break
            if m["media_type"] == "REPOST_FACADE":
                continue
            try:
                ins = {x["name"]: x["values"][0]["value"] for x in get(f"{m['id']}/insights", metric=METRICS)["data"]}
            except RuntimeError as e:
                print("인사이트 못 읽음:", e)
                ins = {}
            ts = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(KST)
            posts.append({"date": ts.strftime("%Y-%m-%d %H:%M"), "title": first_line(m.get("text")), "url": m["permalink"],
                          "views": ins.get("views"), "likes": ins.get("likes"), "replies": ins.get("replies"),
                          "reposts": ins.get("reposts"), "quotes": ins.get("quotes"), "shares": ins.get("shares")})
        after = page.get("paging", {}).get("cursors", {}).get("after")
        if not page["data"] or not page.get("paging", {}).get("next"):
            break
    th["posts"] = posts
    th["updated"] = now.strftime("%Y-%m-%d %H:%M")
    sd.save(data)
    print(f"스레드 갱신 {th['updated']} · 팔로워 {followers:,} · 일별 {len(th['daily'])}일 · 게시물 {len(posts)}개")


if __name__ == "__main__":
    TOKEN = threads_token.get_token()
    UID = sd.env("THREADS_USER_ID")
    main()
