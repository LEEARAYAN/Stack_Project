# 인수인계: 노트북 → 데스크탑 (2026.12.19.)

노트북에서 한 작업과 지금 상태, 데스크탑에서 이어 할 일을 정리한다. 자세한 경과는 [dev-log.md](dev-log.md) 2026.12.19. 항목과 [chat-log/2026-12-19.md](chat-log/2026-12-19.md) 1~19장.

## 1. 지금 상태

| 항목 | 상태 |
|---|---|
| GitHub 저장소 | https://github.com/LEEARAYAN/Stack_Project (공개), `main` 커밋 4개, 이 컴퓨터와 같음 |
| 소개 페이지 | https://leearayan.github.io/Stack_Project/ (GitHub Pages, `main` / `/docs`, 켜짐) |
| 커밋 작성자 | `LEEARAYAN <319375493+LEEARAYAN@users.noreply.github.com>` (저장소 설정, `.git/config`) |
| 데이터 차단 | `.gitignore` + 커밋 차단 훅 `.githooks/pre-commit` (`core.hooksPath=.githooks`, 저장소 설정) |
| 시험 | 119개 모두 통과(2026.12.19., 노트북 x64 가상 환경) |
| 화면 | 구현: SPC · 공정 능력, 데이터셋 목록. 시안: RAM B·C(보류), SPC A~D |

## 2. 노트북에서 한 일 (2026.12.19.)

1. **작업 환경 이동**: 노트북(Windows ARM64)에 패키지 설치. Streamlit 1.x가 쓰는 pyarrow가 ARM64를 지원하지 않아 x64 Python 3.12.10으로 가상 환경 `C:\Users\raimt\.venvs\stack`을 만듦(OneDrive 밖)
2. **UI 목록 정리**: 구현 2개, 시안 여러 개, 화면 없음 5개(공정 개요, FMECA, P-FMEA, 지식 관리, 통합 대시보드)
3. **GitHub 공개 준비**: 데이터 제외("껍데기"만), 데이터 업로드 차단 훅, noreply 메일, README를 소개용으로 새로 씀
4. **출발 질문 변경**: "방산에서 익힌 RAM·PSA 업무를 SPC와 조합하면 더 좋은 결과물이 나오지 않을까?" (CLAUDE.md, README, 설계서 1.0절 1.4판, 소개 페이지)
5. **유료 규격 정리**: 공개 문서에서 AIAG-VDA 평가표 번역과 보관 파일 이름을 지움. 원본은 `resources/notes/`(비공개). CLAUDE.md에 규칙 추가
6. **이력 다시 만들기**: 옛 커밋 2개(번역 평가표 포함)를 지우려고 커밋 하나로 합쳐 강제로 올림
7. **소개 페이지**(`docs/index.html`)
   - 설계 중심 구성: 개요 → 폐루프 → 설계 구조(계층, 데이터 모델, 핵심 설계 결정 6개) → 계산 모듈 → 화면 → 진행 → 개발 과정 → 의견
   - 지표 타일 삭제. 데이터는 "동작 확인용 시험 데이터" 한 줄
   - 글자 넘침 수정(한 줄 칸은 "…" 줄임 + 마우스를 올리면 전체 글자)
8. **개발 방식 공개**: 본인(무엇을 · 왜)과 Claude Code(어떻게)의 역할 구분을 README와 페이지에 넣음
9. **의견 요청**: GitHub Issues 새 글 링크(페이지 맨 아래, 왼쪽 막대, README 끝). 방문 집계는 하지 않기로 함

## 3. 데스크탑에서 처음 할 일

이 폴더는 OneDrive로 동기화되므로 `.git`(저장소 설정, 훅 설정 포함)도 함께 넘어간다.

1. OneDrive 동기화가 끝났는지 확인한 뒤 상태를 본다.

   ```powershell
   git status -sb
   git log --oneline -5
   ```

   `main...origin/main`이고 맨 위가 이 문서를 올린 커밋이면 정상이다.
2. 시험을 돌린다(데스크탑 Python 3.15.3 기준).

   ```powershell
   python -m pytest -q
   ```

3. 처음 `git push`할 때 브라우저로 GitHub 로그인을 한 번 한다(Git Credential Manager).

**주의**
- 노트북과 데스크탑에서 동시에 git 작업을 하지 않는다. OneDrive가 `.git` 안의 파일을 덮어써 저장소가 깨질 수 있다. 한쪽에서 커밋·푸시하고 동기화가 끝난 뒤 다른 쪽에서 작업한다.
- 노트북 가상 환경(`C:\Users\raimt\.venvs\stack`)은 OneDrive 밖이라 넘어가지 않는다. `.claude/launch.json`의 `streamlit-laptop`은 노트북 전용이고, 데스크탑은 기존 `streamlit` 설정을 쓴다.
- 소개 페이지 미리 보기: `.claude/launch.json`의 `pages`(포트 8600)

## 4. 남은 일

**GitHub·공개 관련**
- [ ] 옛 커밋 주소가 GitHub 캐시에 남아 있음(커밋 번호를 알아야 열림). 완전히 지우려면 GitHub 지원팀에 캐시 삭제 요청, 또는 저장소를 지우고 다시 만들기(직접)
- [ ] GitHub 설정 "Keep my email addresses private" 켜기(직접)
- [ ] 라이선스 정하기(지금 없음 = 모든 권리 보유)
- [ ] 포트폴리오 사이트에 소개 페이지 주소 걸기

**프로젝트**
- [ ] [open-decisions.md](open-decisions.md)의 미정 항목 11개. 1번 RAM 화면 시안 B·C 승인("큐")이 다음 구현의 시작점
- [ ] 화면 없음 5개: 공정 개요, FMECA, P-FMEA, 지식 관리, 통합 대시보드(시안 먼저)
- [ ] UI 수정(사용자가 예고함)
- [ ] 화면을 새로 만들거나 고치면 소개 페이지의 화면 이미지와 진행 현황도 갱신

## 5. 소개 페이지 고치는 방법

1. `docs/index.html`을 고친다. 화면 이미지는 `docs/mockups/` 아래 PNG를 쓴다.
2. 미리 보기(`pages`)에서 1 920과 1 280 너비로 글자 잘림을 확인한다.
3. 커밋·푸시하면 1~2분 뒤 공개 페이지에 반영된다.
4. 공개 문서에는 유료 규격의 표·문구(번역 포함)와 보관 파일 이름을 적지 않는다(CLAUDE.md).
