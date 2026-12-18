"""틱톡 neob_official — 틱톡 공식 통로(개발자 앱 「IS 대시보드」 샌드박스, 읽기 전용) → social.js 의 tt

팔로워·받은 좋아요·영상 수 + 영상별 조회·좋아요·댓글·공유 (최근 100개).
열쇠: Secrets TIKTOK_CLIENT_KEY·TIKTOK_CLIENT_SECRET·TIKTOK_REFRESH_TOKEN(처음 한 번).
틱톡은 갱신할 때마다 새 갱신 열쇠를 줄 수 있어 → 스레드처럼 암호 건 collector/tiktok_token.enc 에 남긴다(TOKEN_KEY로 풂).
열쇠가 끊겼으면(1년 넘게 못 씀·앱 연결 해제): 이 PC tools/tiktok_auth.py로 다시 연결 → 새 TIKTOK_REFRESH_TOKEN을 Secrets에 넣고 tiktok_token.enc 삭제.
"""
import json
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

import common as c
from threads_token import _openssl

ENC = Path(__file__).resolve().parent / "tiktok_token.enc"
API = "https://open.tiktokapis.com/v2/"
HANDLE = "neob_official"
MAX_VIDEOS = 100


def access_token():
    c.env("TOKEN_KEY")
    refresh = json.loads(_openssl(["-d"], ENC.read_text(encoding="utf-8").strip()))["refresh"] if ENC.exists() \
        else c.env("TIKTOK_REFRESH_TOKEN")
    form = {"client_key": c.env("TIKTOK_CLIENT_KEY"), "client_secret": c.env("TIKTOK_CLIENT_SECRET"),
            "grant_type": "refresh_token", "refresh_token": refresh}
    req = urllib.request.Request(API + "oauth/token/", data=urllib.parse.urlencode(form).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "access_token" not in res:
        raise SystemExit(f"틱톡 열쇠 갱신 실패: {res.get('error')} {res.get('error_description')} — CLAUDE.md '열쇠' 참고")
    if res.get("refresh_token") and (res["refresh_token"] != refresh or not ENC.exists()):
        ENC.write_text(_openssl([], json.dumps({"refresh": res["refresh_token"]})) + "\n", encoding="utf-8")
        print("틱톡 갱신 열쇠 저장함")
    return res["access_token"]


def api(tok, path, fields, body=None):
    req = urllib.request.Request(API + path + "?fields=" + fields, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if res.get("error", {}).get("code") not in (None, "ok"):
        raise SystemExit(f"틱톡 {path}: {res['error']}")
    return res["data"]


def first_line(text):
    for line in (text or "").splitlines():
        line = line.strip()
        if line:
            return line[:60] + ("…" if len(line) > 60 else "")
    return "(글 없음)"


def main():
    tok = access_token()
    u = api(tok, "user/info/", "display_name,follower_count,likes_count,video_count")["user"]
    videos, cursor = [], None
    while len(videos) < MAX_VIDEOS:
        d = api(tok, "video/list/", "id,title,video_description,create_time,share_url,view_count,like_count,comment_count,share_count",
                {"max_count": 20, **({"cursor": cursor} if cursor else {})})
        for v in d.get("videos", []):
            videos.append({"id": v["id"], "date": datetime.fromtimestamp(v["create_time"], c.KST).strftime("%Y-%m-%d %H:%M"),
                           "title": first_line(v.get("title") or v.get("video_description")),
                           "url": (v.get("share_url") or "").split("?")[0],   # 꼬리표(utm_source=Client key) 제거
                           "views": v.get("view_count"), "likes": v.get("like_count"),
                           "comments": v.get("comment_count"), "shares": v.get("share_count")})
        if not d.get("has_more"):
            break
        cursor = d.get("cursor")
    # 같은 홍보 문구를 여러 영상에 붙이는 경우가 많아, 3번 넘게 겹치는 문구는 '게시일 영상'으로 바꿔 구분
    seen = {}
    for v in videos:
        seen[v["title"]] = seen.get(v["title"], 0) + 1
    for v in videos:
        if seen[v["title"]] > 2:
            v["title"] = f"{v['date'][5:10].replace('-', '/')} {v['date'][11:]} 영상"

    data = c.load()
    now = c.now()
    stamp = now.strftime("%Y-%m-%d %H:%M")
    tt = data.setdefault("tt", {})
    tt.update(account=HANDLE, name=u.get("display_name", ""), url=f"https://www.tiktok.com/@{HANDLE}", source="공식 통계",
              videos=videos, videosChecked=stamp, updated=stamp)
    tt["history"] = c.put_row(tt.get("history", []),
                              [now.date().isoformat(), u["follower_count"], u["likes_count"], u["video_count"]])
    c.save(data)
    print(f"틱톡 {stamp} · 팔로워 {u['follower_count']:,} · 좋아요 {u['likes_count']:,} · 영상 {u['video_count']}개 · 영상별 {len(videos)}개")


if __name__ == "__main__":
    main()
