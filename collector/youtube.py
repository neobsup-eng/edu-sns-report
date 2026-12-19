"""네오비TV 우리 영상 → data.js 의 YT.results / YT.schedule  (유튜브 공개 페이지, 로그인·열쇠 필요 없음)

  1. 일정표에서 '비공개 업로드'였던 영상이 공개됐으면 제목으로 찾아 '업로드 완료' 처리
  2. 일정표에 없는 영상이라도 설명란에 우리 측정 링크(OUR_LINKS)가 있거나 제목에 우리 시리즈 이름(OUR_TITLES)이 있으면 자동으로 일정표에 추가
  3. 공개 영상마다 조회수·좋아요를 YT.results log에 한 줄 추가
클릭률·평균 시청·시청시간 같은 스튜디오 값은 공개 페이지에 없어 자동으로 못 채운다(스튜디오에서 보고 손으로).
교육팀 새 영상에 다른 측정 링크를 쓰면 OUR_LINKS 에 코드를 추가한다 (옛 코드는 지우지 말 것).

원래 부동산이즈블로그/tools/weekly_sns_report.py 의 유튜브 부분을 옮긴 것.
"""
import json
import re
import time
from datetime import datetime

import common as c
from common import KST, get

CHANNEL = "UCu573dHQd6y_PxBEpoITkpA"   # 네오비TV
OUR_LINKS = {"6Dx1tVr": "부동산이지", "ZYLOWWv": "부동산이즈", "nYReUVC": "부동산이즈", "rPjzYvY": "부동산이즈"}
# 측정 링크 없이 올리는 우리 시리즈는 제목에 들어간 말로 알아봄 (12/18: 피클 AI 활용 1편이 링크가 없어 빠졌음)
OUR_TITLES = {"중개사 AI 활용": "네오비AI"}
NOW = c.now()
STAMP = NOW.strftime("%Y-%m-%d %H:%M")


def log(msg):
    print(msg)


def norm(t):
    """제목 비교용: 이모지·기호·공백 빼고 글자만"""
    return re.sub(r"[^0-9A-Za-z가-힣]", "", t)


# ───────────────────────── data.js 읽기 ─────────────────────────
SCHED_RE = re.compile(
    r'\{plan:"(?P<plan>[^"]*)"(?:, uploaded:"(?P<uploaded>[^"]*)")?, brand:"(?P<brand>[^"]*)", type:"(?P<type>[^"]*)", '
    r'status:"(?P<status>[^"]*)"(?:, id:"(?P<id>[^"]*)")?,\s*title:"(?P<title>(?:[^"\\]|\\.)*)"\}')
# log: [] (아직 조회수를 한 번도 못 읽은 영상)도 읽어야 다음 실행에서 채움 (12/19: 스튜디오 목록으로 넣은 44편이 빈 채로 남았음)
RESULT_RE = re.compile(r'"(?P<id>[\w-]{11})": \{\s*published: "(?P<pub>[^"]+)",\s*log: (?P<log>\[\[.*?\]\]|\[\])', re.S)


def read_schedule(text):
    out = []
    for m in SCHED_RE.finditer(text):
        d = m.groupdict()
        d["title"] = json.loads(f'"{d["title"]}"')
        d["raw"] = m.group(0)
        out.append(d)
    return out


def read_results(text):
    return {m["id"]: {"published": m["pub"], "log": json.loads(m["log"])} for m in RESULT_RE.finditer(text)}


def read_posts(text):
    return [json.loads(m) for m in re.findall(r'\{"title": .*?"srcNote": "[^"]*"\}', text)]


def read_compare_long(text):
    m = re.search(r"compare: \{.*?long: \[(.*?)\n    \],", text, re.S)
    return json.loads("[" + m.group(1) + "]") if m else []


# ───────────────────────── 유튜브 공개 페이지 ─────────────────────────
MISSES = [0]   # 재시도 끝에도 숫자 못 받은 영상 수


def video_page(vid):
    """공개 페이지에서 조회수가 보일 때까지 최대 5번 (클라우드 서버 주소는 유튜브가 가끔 숫자 없는 페이지를 줌 → 쉬었다 다른 주소로)
    2026-12-11: 유튜브가 서버를 통째로 막은 날은 영상마다 95초씩 기다리다 15분을 넘겨 인스타·스레드까지 못 돌았음
    → 3편 연속 실패하면 막힌 날로 보고 나머지는 한 번씩만 시도"""
    urls = [f"https://www.youtube.com/watch?v={vid}", f"https://www.youtube.com/shorts/{vid}", f"https://m.youtube.com/watch?v={vid}"]
    waits = [0] if MISSES[0] >= 3 else [0, 5, 15, 30, 45]
    for i, wait in enumerate(waits):
        time.sleep(wait)
        s = get(urls[i % len(urls)], {"Cookie": "CONSENT=YES+1; SOCS=CAI"})
        if re.search(r'"viewCount":"\d+"', s):
            MISSES[0] = 0
            return s
    MISSES[0] += 1
    return s


def video_public(vid):
    s = video_page(vid)
    views = re.search(r'"viewCount":"(\d+)"', s)
    if not views:
        return None
    likes = re.search(r'"likeCount":"(\d+)"', s)
    pub = re.search(r'"publishDate":"([^"]+)"', s)
    pub_local = None
    if pub:
        pub_local = datetime.fromisoformat(pub.group(1)).astimezone(KST).strftime("%Y-%m-%d %H:%M")
    desc = re.search(r'"shortDescription":"((?:[^"\\]|\\.)*)"', s)
    length = re.search(r'"lengthSeconds":"(\d+)"', s)
    return {"views": int(views.group(1)), "likes": int(likes.group(1)) if likes else None, "published": pub_local,
            "desc": json.loads(f'"{desc.group(1)}"') if desc else "", "length": int(length.group(1)) if length else None}


SHORTS_SEEN = set()


def channel_public_titles():
    """채널 공개 쇼츠·롱폼 최신 목록 {영상ID: 제목}. 쇼츠 ID는 SHORTS_SEEN에도 담음"""
    found = {}
    s = get(f"https://www.youtube.com/channel/{CHANNEL}/shorts")
    for vid, title in re.findall(r'"reelWatchEndpoint":\{"videoId":"([\w-]{11})".*?"primaryText":\{"content":"((?:[^"\\]|\\.)*)"', s):
        found.setdefault(vid, json.loads(f'"{title}"'))
        SHORTS_SEEN.add(vid)
    s = get(f"https://www.youtube.com/channel/{CHANNEL}/videos")
    ids = []
    for vid in re.findall(r'"videoId":"([\w-]{11})"', s):
        if vid not in ids:
            ids.append(vid)
    for vid in ids[:15]:   # 하루 4편씩 올리는 날도 있어 넉넉히 (11/28 사용가이드)
        try:
            o = json.loads(get(f"https://www.youtube.com/oembed?url=https://youtu.be/{vid}&format=json"))
            found.setdefault(vid, o["title"])
        except Exception as e:
            log(f"oembed 실패 {vid}: {e}")
    return found


def update_youtube(text):
    sched = read_schedule(text)
    results = read_results(text)
    changes = []

    # 1) 비공개였던 영상이 공개됐는지 (제목으로 찾기)
    try:
        public = channel_public_titles()
    except Exception as e:
        public = {}
        log(f"채널 목록 읽기 실패: {e}")
    by_title = {norm(t): vid for vid, t in public.items()}
    for s in sched:
        if s["id"] or s["status"] in ("기획 중", "제작 중"):
            continue
        vid = by_title.get(norm(s["title"]))
        if not vid or vid in results:
            continue
        info = video_public(vid)
        day = (info or {}).get("published", STAMP)[:10]
        new = (f'{{plan:"{s["plan"] or day}", uploaded:"{day}", brand:"{s["brand"]}", type:"{s["type"]}", '
               f'status:"업로드 완료", id:"{vid}",\n     title:{json.dumps(s["title"], ensure_ascii=False)}}}')
        text = text.replace(s["raw"], new, 1)
        entry = (f'    "{vid}": {{\n      published: "{(info or {}).get("published") or STAMP}",\n'
                 f'      log: [],\n      sources: [],\n      note: ""\n    }},\n')
        text = re.sub(r"(  results: \{\n)", lambda m: m.group(1) + entry, text, count=1)
        results[vid] = {"published": (info or {}).get("published") or STAMP, "log": []}
        changes.append(f"공개 확인: {s['title'][:30]} ({vid})")

    # 1-2) 일정표에 없는 우리 영상 자동 추가 (2026-11-28: 예약 업로드한 이지 사용가이드 10편이 일정표에 없어 대시보드에서 빠졌던 일)
    #   설명란에 OUR_LINKS 짧은 링크가 있는 공개 영상만. 쇼츠 탭에 있으면 쇼츠, 아니면 롱폼
    known = set(results) | {s["id"] for s in sched if s["id"]}
    for vid, title in public.items():
        if vid in known:
            continue
        try:
            info = video_public(vid)
        except Exception as e:
            log(f"새 영상 확인 실패 {vid}: {e}")
            continue
        desc = (info or {}).get("desc", "")
        codes = [c for c in re.findall(r"vo\.la/(\w+)", desc) if c in OUR_LINKS]
        if "bdseasy.com/sign-up" in desc:   # 2026-11-30부터 부동산이지 측정 링크
            codes.append("6Dx1tVr")
        series = next((b for k, b in OUR_TITLES.items() if k in title), None)
        if not info or not (codes or series):
            continue
        brand = series or ("부동산이즈" if any(OUR_LINKS[c] == "부동산이즈" for c in codes) else "부동산이지")
        kind = "쇼츠" if vid in SHORTS_SEEN else "롱폼"
        day = (info["published"] or STAMP)[:10]
        line = (f'    {{plan:"{day}", uploaded:"{day}", brand:"{brand}", type:"{kind}", status:"업로드 완료", id:"{vid}",\n'
                f'     title:{json.dumps(title, ensure_ascii=False)}}},\n')
        text = re.sub(r"(  schedule: \[\n)", lambda m: m.group(1) + line, text, count=1)
        entry = (f'    "{vid}": {{\n      published: "{info["published"] or STAMP}",\n'
                 f'      log: [],\n      sources: [],\n      note: ""\n    }},\n')
        text = re.sub(r"(  results: \{\n)", lambda m: m.group(1) + entry, text, count=1)
        results[vid] = {"published": info["published"] or STAMP, "log": []}
        changes.append(f"새 영상 자동 추가: {brand[-2:]} {kind} {title[:30]} ({vid})")

    # 2) 공개 영상마다 조회수·좋아요 한 줄 추가
    for vid, r in results.items():
        try:
            info = video_public(vid)
        except Exception as e:
            log(f"영상 읽기 실패 {vid}: {e}")
            continue
        if not info:
            log(f"조회수 없음(비공개?) {vid}")
            continue
        row = [STAMP, info["views"], None, None, None, None, None, info["likes"], None, None]
        studio = [l for l in r["log"] if l[2] is not None]
        note = f"조회수·좋아요는 {NOW:%m/%d %H:%M} 공개 페이지 기준"
        note += (f", 시청시간·노출·클릭률·평균 시청·댓글·구독은 {studio[-1][0][5:].replace('-', '/')} 스튜디오 확인값"
                 if studio else " (스튜디오 상세 수치는 확인 후 반영)")
        r["log"].append(row)
        block = re.search(rf'"{vid}": \{{.*?\n    \}}', text, re.S)
        b = block.group(0)
        rows = ",\n            ".join(json.dumps(l, ensure_ascii=False, separators=(",", ":")) for l in r["log"])
        b2 = re.sub(r"log: \[.*?\]\]|log: \[\]", lambda m: f"log: [{rows}]", b, count=1, flags=re.S)
        if 'note: "' in b2:
            b2 = re.sub(r'note: "[^"]*"', lambda m: f'note: "{note}"', b2)
        else:
            b2 = b2[:-6] + f',\n      note: "{note}"' + b2[-6:]
        text = text.replace(b, b2, 1)
        changes.append(f"{vid} 조회 {info['views']:,} 좋아요 {info['likes']}")
    return text, changes


def main():
    text, changes = update_youtube(c.DATA.read_text(encoding="utf-8"))
    c.DATA.write_text(text, encoding="utf-8", newline=chr(10))
    print(f"유튜브 갱신 {STAMP} · {len(changes)}건")
    for ch in changes:
        print(" ", ch)


if __name__ == "__main__":
    main()
