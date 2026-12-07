"""공용: social.js 읽기/쓰기, 열쇠(환경변수) 읽기, 한국 시간.

GitHub Actions(클라우드)에서 돈다 → 열쇠는 GitHub 저장소 Settings > Secrets 에 넣고 workflow가 환경변수로 넘겨준다.
내 PC에서 시험할 때는 같은 이름의 환경변수를 잡고 실행하면 된다.
"""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOCIAL = ROOT / "social.js"
DATA = ROOT / "data.js"
KST = timezone(timedelta(hours=9))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
HEAD = "// 블로그·인스타그램·스레드(·틱톡·네이버 클립) 숫자 — collector/ 프로그램이 자동으로 씀 (손으로 고치지 말 것)\nconst SOCIAL = "


def now():
    return datetime.now(KST)


def load():
    text = SOCIAL.read_text(encoding="utf-8")
    return json.loads(text[text.index("{"):text.rstrip().rstrip(";").rindex("}") + 1])


def save(data):
    SOCIAL.write_text(HEAD + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8", newline="\n")


def env(key):
    v = os.environ.get(key, "").strip()
    if not v:
        raise SystemExit(f"환경변수 {key}가 없습니다 (GitHub Secrets에 넣었는지 확인)")
    return v


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ko-KR", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def put_row(rows, row):
    """날짜(row[0])가 같은 줄은 바꾸고, 없으면 추가 — 날짜순 정렬"""
    rows = [r for r in rows if r[0] != row[0]] + [row]
    return sorted(rows, key=lambda r: r[0])
