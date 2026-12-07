"""네이버 블로그 공개 정보 → social.js 의 SOCIAL.blog  (로그인·열쇠 필요 없음)

  - 이웃 수·누적 방문자 → history 에 오늘 날짜 한 줄 [날짜, 이웃 수, 누적 방문자]
  - 일별 방문자(네이버 공개 카운터, 최근 5일) → visitors  (매일 돌면서 쌓임, 오늘 값은 다음 날 다시 고쳐 씀)
  - 최근 글 30개: 제목·게시일·카테고리·공감·댓글·공유 → posts

글별 조회수·유입 경로는 블로그 주인 로그인(관리자 통계)이 있어야 보여서 여기서는 못 가져온다.
블로그를 바꾸려면 BLOG_ID 만 고치면 된다.
"""
import json
import re
from datetime import datetime

import common as c

BLOG_ID = "neovoll"
POSTS = 30
MOBILE = {"Referer": f"https://m.blog.naver.com/{BLOG_ID}"}


def main():
    data = c.load()
    b = data.setdefault("blog", {})
    now = c.now()

    info = json.loads(c.get(f"https://m.blog.naver.com/api/blogs/{BLOG_ID}", MOBILE))["result"]
    b.update(account=BLOG_ID, name=info["blogName"], url=f"https://blog.naver.com/{BLOG_ID}")
    b["history"] = c.put_row(b.get("history", []), [now.date().isoformat(), info["subscriberCount"], info["totalVisitorCount"]])

    xml = c.get(f"https://blog.naver.com/NVisitorgp4Ajax.nhn?blogId={BLOG_ID}")
    rows = b.get("visitors", [])
    for day, cnt in re.findall(r'id="(\d{8})" cnt="(\d+)"', xml):
        rows = c.put_row(rows, [f"{day[:4]}-{day[4:6]}-{day[6:]}", int(cnt)])
    b["visitors"] = rows

    items = json.loads(c.get(f"https://m.blog.naver.com/api/blogs/{BLOG_ID}/post-list?categoryNo=0&itemCount={POSTS}&page=1",
                             MOBILE))["result"]["items"]
    b["posts"] = [{"date": datetime.fromtimestamp(i["addDate"] / 1000, c.KST).strftime("%Y-%m-%d %H:%M"),
                   "title": i["titleWithInspectMessage"], "url": f"https://blog.naver.com/{BLOG_ID}/{i['logNo']}",
                   "category": i.get("categoryName"), "likes": i.get("sympathyCnt"), "comments": i.get("commentCnt"),
                   "shares": i.get("shareCnt")} for i in items]
    b["updated"] = now.strftime("%Y-%m-%d %H:%M")
    c.save(data)
    print(f"블로그 갱신 {b['updated']} · 이웃 {info['subscriberCount']:,} · 방문자 기록 {len(rows)}일 · 글 {len(items)}개")


if __name__ == "__main__":
    main()
