"""매일 17시(한국) GitHub Actions가 부르는 본체 — 채널별 수집 프로그램을 차례로 돌린다.

하나가 실패해도 나머지는 계속하고, 마지막에 실패한 채널이 있으면 실패로 끝낸다
(→ GitHub가 저장소 주인에게 실패 메일을 보냄 · 저장소 Actions 탭에 빨간 X).
새 채널(틱톡·네이버 클립 등)을 연결하면 STEPS 에 프로그램 이름을 추가한다.
"""
import os
import subprocess
import sys
from pathlib import Path

import common as c

HERE = Path(__file__).resolve().parent
# 유튜브·네이버 클립은 대표님 PC(부동산이즈블로그/tools/edu_pc_collect.py, 매일 16:40)에서 모아 push
#   유튜브: 12/17~ 클라우드 서버를 유튜브가 막음(429·시간 초과) / 클립: 네이버 로그인이 필요
STEPS = ["naver_blog.py", "instagram.py", "threads.py", "tiktok.py"]


def main():
    failed = []
    for step in STEPS:
        print(f"── {step}", flush=True)
        try:
            r = subprocess.run([sys.executable, str(HERE / step)], cwd=HERE, timeout=900,
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        except subprocess.TimeoutExpired:   # 2026-12-11: 유튜브가 시간 초과로 멈추자 뒤 채널까지 통째로 건너뛰었음
            print(f"{step} 15분 넘어 중단", flush=True)
            failed.append(step)
            continue
        if r.returncode != 0:
            failed.append(step)
    data = c.load()
    data["updated"] = c.now().strftime("%Y-%m-%d %H:%M")   # 화면 위 '마지막 업데이트'
    c.save(data)
    if failed:
        sys.exit(f"실패: {', '.join(failed)}")


if __name__ == "__main__":
    main()
