# 교육팀 SNS 성과 대시보드 — 클로드 코드 작업 안내

교수님이 매주 보시는 교육팀 SNS 성과 화면이다. 링크: https://neobsup-eng.github.io/edu-sns-report/
교육팀 담당자가 이 저장소 주소를 붙여넣고 "○○ 고쳐줘", "틱톡 계정 연결해줘"처럼 말하면, 이 문서대로 고쳐서 올린다.
요청하는 사람은 개발자가 아니다. 설명은 쉬운 말로, 결정이 필요한 것만 묻는다.

## 구조
| 파일 | 하는 일 |
|---|---|
| `index.html` | 화면 전체 (탭: 네이버 블로그·유튜브·인스타그램·틱톡·스레드·네이버 클립·링크 전환) |
| `social.js` | 블로그·인스타·스레드(·틱톡·클립) 숫자. **collector가 통째로 다시 쓰는 파일이라 손으로 고치지 않는다** |
| `data.js` | 유튜브 일정표(`YT.schedule`)·영상별 기록(`YT.results`)·채널 비교(`YT.compare`)·링크 전환(`LINKS_REAL`). 일정표·링크는 손으로 고침 (스튜디오 값은 대표님 PC가 자동) |
| `collector/` | 숫자 모으는 프로그램. `run.py`가 `STEPS` 순서대로 실행 |
| `.github/workflows/daily.yml` | 매일 17시 무렵(한국, 대표님 PC가 16:50 수집 뒤 바로 부름 · 예비 예약 17:37) 클라우드에서 `collector/run.py` 실행(블로그·인스타·스레드·틱톡) → 바뀐 숫자 commit → 링크 자동 반영 |

채널별 수집 방법:
- **네이버 블로그 neovoll** (`collector/naver_blog.py`) — 로그인 없이 공개 정보: 이웃 수·누적 방문자·일별 방문자(최근 5일씩, 매일 쌓임)·최근 글 30개의 공감·댓글·공유. 글별 조회수·유입 경로는 블로그 주인 로그인이 있어야 해서 없음. 블로그를 바꾸려면 `BLOG_ID`만 바꾼다.
- **유튜브 네오비TV** (`collector/youtube.py`) — 공개 페이지 조회수·좋아요. **12/17부터 유튜브가 클라우드 서버를 막아(429) 대표님 PC가 매일 16:50에 돌려 push한다**(아래 네이버 클립과 같은 도구 `tools/edu_pc_collect.py`). 설명란에 `OUR_LINKS` 측정 링크가 있거나 제목에 `OUR_TITLES` 시리즈 이름(예: "중개사 AI 활용")이 있는 새 영상은 일정표에 자동 추가. 그 외 교육팀 영상은 `YT.schedule`에 직접 넣거나, 교육팀이 쓰는 측정 링크 코드를 `OUR_LINKS`에 추가. 클릭률·평균 시청·쇼츠 본 비율은 스튜디오(로그인)에서만 보여서 대표님 PC의 `tools/edu_yt_studio.py`가 매일 16:50 스튜디오 전용 크롬으로 읽어 넣는다(12/18~).
- **인스타그램 neob121014** (`collector/instagram.py`) — 메타 공식 통계, 열쇠 `INSTAGRAM_ACCESS_TOKEN`(만료 없음).
- **스레드 neob121014** (`collector/threads.py`) — 메타 공식 통계. 열쇠는 60일 수명이라 `threads_token.py`가 7일마다 갱신해 암호 건 파일 `collector/threads_token.enc`에 남긴다(비밀번호 `TOKEN_KEY`는 Secrets에만).
- **틱톡 neob_official** (`collector/tiktok.py`, 12/18 연결) — 틱톡 공식 통계(개발자 앱 샌드박스): 팔로워·받은 좋아요·영상 수 + 영상별 조회·좋아요·댓글·공유. 열쇠 `TIKTOK_CLIENT_KEY`·`TIKTOK_CLIENT_SECRET`·`TIKTOK_REFRESH_TOKEN`. 갱신 열쇠가 바뀔 수 있어 스레드처럼 `collector/tiktok_token.enc`(TOKEN_KEY로 풂)에 남긴다.
- **네이버 클립 neob_official** (12/18 연결) — 통계는 네이버 로그인이 있어야 해서 **클라우드가 아니라 대표님 PC**에서 모은다: `부동산이즈블로그/tools/edu_pc_collect.py`가 매일 16:50(작업 스케줄러 「교육팀 유튜브·클립 숫자」, 다 올리면 클라우드 갱신을 바로 부름) 유튜브와 클립 스튜디오 숫자를 넣고 push. 그 PC가 꺼져 있던 날은 유튜브·클립 숫자가 전날 그대로다(다음에 켜지면 바로 돔). 로그인이 풀리면 그 PC에서 `python -X utf8 tools/edu_pc_collect.py --login`. 공개 주소는 `https://clip.naver.com/@neob_official`('@' 필수).

## 수정 요청을 받았을 때
1. 저장소를 받아(`git clone`) 고칠 파일을 찾는다. 화면 글자·표·그래프는 `index.html`, 유튜브 영상 목록은 `data.js`.
2. 고친 뒤 **교수님 눈으로** 모든 탭을 본다 — 크롬 headless로 `index.html#blog`, `#yt`, `#ig`, `#tt`, `#th`, `#clip`, `#link` 캡처. 확인할 것: 기간 표시와 실제 날짜가 맞는지, 같은 숫자가 카드·표에서 다르게 나오지 않는지, 0·'-'·빈칸이 이상해 보이지 않는지, 휴대폰 폭(390px), 브라우저 콘솔 오류.
3. commit → push. 1~2분 뒤 위 링크를 새로고침해 바뀐 게 보이는지 확인하고 요청한 사람에게 링크와 함께 알려 준다.
4. 숫자를 바로 새로 받고 싶으면 GitHub 저장소 Actions 탭 → '매일 숫자 갱신' → Run workflow (또는 `gh workflow run daily.yml`).

## 계정 연결 ("틱톡 연결해줘", "클립 연결해줘", "블로그 바꿔줘")
먼저 요청한 사람에게 계정 아이디(주소)를 받는다. 비밀번호는 받지 않는다.
- **틱톡**: 열쇠 없이 공개 프로필에서 읽는 방법이 가장 간단하다. 일반 요청은 틱톡 보안벽에 막히므로 Playwright(헤드리스 크롬)로 `https://www.tiktok.com/@아이디`를 열어 페이지 안 `__UNIVERSAL_DATA_FOR_REHYDRATION__`의 `userInfo.stats`(팔로워·좋아요·영상 수)와 영상 목록을 읽는다. `collector/tiktok.py`를 만들고 `run.py`의 `STEPS`에 추가, `daily.yml`에 Playwright 설치 단계를 넣는다. 화면(`drawTT`)이 기대하는 모양: `SOCIAL.tt = {account, name, url, history:[[날짜, 팔로워, 좋아요 합계, 영상 수]], videos:[{date:"YYYY-MM-DD HH:MM", title, url, views, likes, comments, shares}], videosChecked, source, updated}`. 클라우드에서 막히면 그 사실을 알리고 다른 방법(틱톡 개발자 앱 공식 연결 — 심사 필요)을 제안한다.
- **네이버 클립**: 크리에이터 스튜디오 통계(일별 재생·유입·연령)는 네이버 로그인이 있어야 해서 클라우드에서 바로는 안 된다. 먼저 로그인 없이 `https://clip.naver.com/아이디` 공개 페이지에서 무엇이 보이는지(팔로워·클립별 재생/좋아요) 확인하고, 보이는 것만으로 `collector/naver_clip.py`를 만든 뒤 `drawCLIP`을 그에 맞게 줄인다. 화면이 지금 기대하는 모양: `SOCIAL.clip = {account, url, history:[[날짜, 팔로워]], daily:[[날짜, 재생수]], sources, ages, weekLabel, clips:[{date, title, sec, views, likes, public}], updated}`.
- **블로그 바꾸기**: `collector/naver_blog.py`의 `BLOG_ID` 변경 → `social.js`의 `blog` 항목을 지우고 Actions를 한 번 돌린다(방문자 기록이 새로 쌓임).
- **인스타·스레드 다른 계정으로**: 메타 개발자 앱에서 새 계정의 읽기 전용 토큰을 만들어 Secrets를 바꾼다(아래). 인스타는 `instagram.py`의 `IG_ID`도 바꾼다.
- 새 채널을 붙이거나 계정을 바꾸면 화면 위 `<div class="sub">`의 채널 목록과 각 탭 아래 설명 문구도 맞춘다.

## 열쇠(Secrets) — 저장소 Settings > Secrets and variables > Actions
| 이름 | 내용 |
|---|---|
| `INSTAGRAM_ACCESS_TOKEN` | 인스타 읽기 전용 시스템 사용자 토큰(만료 없음) |
| `THREADS_ACCESS_TOKEN` | 스레드 처음 열쇠 (이후 갱신본은 `threads_token.enc`) |
| `THREADS_USER_ID` | 스레드 계정 번호 |
| `TOKEN_KEY` | `threads_token.enc`·`tiktok_token.enc`를 푸는 비밀번호 |
| `TIKTOK_CLIENT_KEY`·`TIKTOK_CLIENT_SECRET` | 틱톡 개발자 앱 열쇠 |
| `TIKTOK_REFRESH_TOKEN` | 틱톡 처음 갱신 열쇠 (이후 갱신본은 `tiktok_token.enc`) |

- 열쇠는 Secrets에만 둔다. 코드·화면·commit·채팅에 열쇠 값을 적거나 출력하지 않는다. 넣을 때는 `gh secret set 이름`에 표준입력으로 넘긴다.
- **틱톡 열쇠가 끊겼을 때**(Actions에 "틱톡 열쇠 갱신 실패"): 대표님 PC에서 `tools/tiktok_auth.py`로 다시 연결 → 새 갱신 열쇠를 `TIKTOK_REFRESH_TOKEN`에 넣고 `collector/tiktok_token.enc`를 지운 뒤 Actions를 돌린다.
- **스레드 열쇠가 끊겼을 때**(60일 넘게 갱신 못 함, Actions에 스레드 실패): 메타 개발자 화면에서 새 토큰을 만들어 `THREADS_ACCESS_TOKEN`을 바꾸고 `collector/threads_token.enc`를 지운 뒤 Actions를 돌린다.
- 실패하면 GitHub가 저장소 주인 메일로 알린다. 한 채널이 실패해도 나머지 채널은 갱신된다.

## 지킬 것
- 교수님이 보는 화면이다. 교수님이 오류를 먼저 찾는 일이 없게, 올리기 전에 위 2번 점검을 꼭 한다.
- 예시 숫자·지어낸 숫자를 넣지 않는다. 못 가져온 값은 '-'나 "연결 준비 중"으로 둔다.
- `social.js`는 손으로 고치지 않는다(다음 자동 갱신 때 덮어써짐). 고칠 게 있으면 collector를 고친다.
- 저장소는 공개(GitHub Pages 무료)다. 화면에 나가면 안 되는 정보(개인 연락처·열쇠)는 넣지 않는다.
