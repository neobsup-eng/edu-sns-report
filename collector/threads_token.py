"""스레드 열쇠(액세스 토큰) 꺼내기 + 7일마다 자동 갱신.

스레드 열쇠는 60일이 지나면 끊긴다 → 갱신해서 새 열쇠를 어딘가에 남겨야 하는데,
클라우드 프로그램은 GitHub Secrets를 스스로 바꿀 수 없다. 그래서 새 열쇠는 암호를 걸어
collector/threads_token.enc 에 저장한다 (풀 수 있는 비밀번호 TOKEN_KEY는 GitHub Secrets에만 있음).

  - threads_token.enc 가 있으면 그걸 풀어서 쓰고, 없으면 처음 넣은 Secrets THREADS_ACCESS_TOKEN 을 쓴다.
  - 마지막 갱신 후 7일이 지났으면 새로 받아 threads_token.enc 를 다시 쓴다 (workflow가 같이 commit).
열쇠가 끊겼으면(60일 넘게 갱신 못 함): 메타 개발자 화면에서 새 토큰을 만들어 Secrets THREADS_ACCESS_TOKEN 을 바꾸고
threads_token.enc 를 지운다. 자세한 건 CLAUDE.md '열쇠가 끊겼을 때'.
"""
import json
import subprocess
import urllib.parse
from datetime import date
from pathlib import Path

import common as c

ENC = Path(__file__).resolve().parent / "threads_token.enc"
REFRESH_AFTER_DAYS = 7


def _openssl(args, data):
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-pass", "env:TOKEN_KEY", *args],
                       input=data, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"열쇠 파일 암호 처리 실패: {r.stderr.strip()[:200]}")
    return r.stdout


def get_token():
    c.env("TOKEN_KEY")
    if ENC.exists():
        saved = json.loads(_openssl(["-d"], ENC.read_text(encoding="utf-8").strip()))
    else:
        saved = {"token": c.env("THREADS_ACCESS_TOKEN"), "date": "2000-01-01"}
    if (date.today() - date.fromisoformat(saved["date"])).days >= REFRESH_AFTER_DAYS:
        q = urllib.parse.urlencode({"grant_type": "th_refresh_token", "access_token": saved["token"]})
        new = json.loads(c.get(f"https://graph.threads.net/refresh_access_token?{q}"))["access_token"]
        saved = {"token": new, "date": date.today().isoformat()}
        ENC.write_text(_openssl([], json.dumps(saved)) + "\n", encoding="utf-8")
        print("스레드 열쇠 갱신함")
    return saved["token"]
