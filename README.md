# HWPX Toolkit — 한글 문서 생성·편집·변환 도구

한글(한컴오피스) **HWPX 문서를 읽고, 생성하고, 편집하고, 검증하는** Python CLI이자 Claude Code 스킬입니다. HWP(5.x) → HWPX 변환도 지원합니다. MIT 라이선스.

A Python toolkit and Claude Code skill for reading, creating, editing, and validating
Korean HWPX (Hancom Office Hangul) documents, with HWP-to-HWPX conversion support.

소개 페이지: <https://koorukuroo.github.io/hwpx-toolkit/>

- **의존성 없음** — 코어와 CLI는 Python 3.9+ 표준 라이브러리만 사용합니다 (`pip install` 불필요; 동봉한 HWP 변환 엔진은 상위 프로젝트 기준 3.10+). HWP→HWPX 변환(`from-hwp`)도 동봉한 순수 Python 엔진(python-hwpx의 HWP5 리더를 stdlib로 포팅)으로 동작하며, Node.js 18+는 rhwp 폴백 엔진에만 필요합니다.
- **원본 보존 편집** — 문서를 고칠 때 변경된 XML 파트만 교체하고, 나머지 ZIP 엔트리는 **바이트 단위로 동일**하게 유지합니다. 이미지·글꼴·스타일이 재저장으로 손상되지 않습니다.
- **전달 전 검증 게이트** — 모든 편집 커맨드가 `check`를 자동 실행합니다. 구조 오류나 한컴에서 문제를 일으키는 알려진 패턴이 발견되면 종료 코드 2로 실패합니다.
- **실물 검증** — 실제 정부 공고문(.hwp 변환본)과 한컴이 저장한 문서로 구조를 대조하며 만들었고, 생성·편집 산출물이 한컴오피스에서 열리는 것을 확인했습니다.

```bash
# 마크다운 한 장을 한글 문서로
python3 scripts/hwpx.py new 보고서.md -o 보고서.hwpx

# 받은 양식의 빈칸 채우기
python3 scripts/hwpx.py fill 신청서.hwpx --analyze          # 채울 곳 확인
python3 scripts/hwpx.py fill 신청서.hwpx 제출.hwpx --values values.json

# .hwp를 HWPX로 변환하고 내용 검수
python3 scripts/hwpx.py from-hwp 공고문.hwp -o 공고문.hwpx
python3 scripts/hwpx.py lint 공고문.hwpx
```

---

## 설치

저장소를 받은 뒤 바로 실행할 수 있습니다.

```bash
git clone https://github.com/koorukuroo/hwpx-toolkit
cd hwpx-toolkit
python3 scripts/hwpx.py validate 아무문서.hwpx      # 동작 확인
```

**Claude 스킬로 등록**하려면 스킬 디렉터리에 연결합니다.

```bash
ln -s "$(pwd)" ~/.claude/skills/hwpx-toolkit
```

`SKILL.md`가 진입점이며, 어떤 요청에 어떤 커맨드를 쓸지에 대한 의사결정 트리와 필수 규칙이 담겨 있습니다.

**선택 사항** — `from-hwp`의 기본 엔진은 `vendor/pyhwpx_hwp5/`(python-hwpx 7.1.0 HWP5 리더, Apache-2.0)로 추가 설치가 없습니다. python 엔진이 읽지 못하는 파일(손상 등)은 Node.js 18+가 있을 때 `vendor/rhwp/`(@rhwp/core WASM, MIT)로 자동 폴백합니다.

---

## 커맨드

모든 커맨드는 결과를 JSON으로 출력합니다(`extract` 제외). 실패 시 `{"ok": false, "error": ...}`와 종료 코드 2를 반환합니다.

### 읽기·분석

| 커맨드 | 설명 |
|--------|------|
| `extract <file> [--format text\|markdown]` | 본문 텍스트 추출. 중첩 표·글상자·머리말/꼬리말·각주 포함, 병합 셀은 격자로 정렬, 셀 줄바꿈은 markdown에서 `<br>` |
| `analyze <file> [--slots]` | 페이지 설정·스타일 수·표 구조 리포트. `--slots`는 편집 가능한 문단/셀 목록 |
| `validate <file>` | ZIP·XML 구조와 ID 참조 정합성 검증 |
| `check <file>` | **전달 전 필수 게이트** — validate(ID 참조 + 한컴 열기 안전 구조 규칙: secPr pagePr/margin, 표·셀 필수 요소, 누름틀 짝, 도형 행렬, hp:t 안 탭 문자, 오래된 lineseg 캐시, manifest·secCnt) + 사고 패턴(글자 테두리 버그, 세로쓰기 오변환, 깨진 이미지 참조) + 경고(셀 넘침 추정, 쪽보다 긴 표, 중복 id) |
| `guard <out> --reference <원본> [--rules r.json] [--max-growth 1.1] [--max-unchanged-ratio 0.35] [--no-default-placeholders] [--strict-structure]` | 원본 대비 검사 — 비변경 엔트리 바이트 동일, 필수/금지 키워드, 미완성 표시(`○○`·`{{}}`·`<<>>`·`. . .`·TODO·TBD), 글자 수 증가, 원문 잔존 비율, 구조 동일성(문단 수·표 모양·쪽나눔·그림 수; 기본 경고, `--strict-structure`면 오류) |
| `unpack <file> <dir>` / `pack <dir> <out> [--source 원본]` | ZIP 해체·재조립 (XML 직접 수정용, `--source`로 바이트 보존) |

### 생성

| 커맨드 | 설명 |
|--------|------|
| `new <input.md> -o <out> [--theme base\|gonmun\|report\|modern] [--title 제목]` | 마크다운 → HWPX. 제목·3단계 목록·GitHub 표·`**굵게**`·`` `코드` ``·인용·코드 블록·`---` 쪽나눔·그림(PNG/JPEG)·YAML 머리말. 글꼴·색·목록 기호·표 선은 테마가 정합니다 |
| `build --section <sec.xml> -o <out> [--theme] [--title]` | section0.xml을 직접 써서 조립 |
| `render <file> -o <dir> [--format svg\|html] [--pages 2-4] [--png]` | 쪽 미리보기. 한컴 없이 `page-N.svg`(macOS는 `--png`로 PNG까지)를 만들어 레이아웃을 눈으로 확인합니다. 동봉 rhwp 렌더러(Node.js 18+) 사용 |
| `from-hwp <input.hwp> -o <out> [--engine auto\|python\|rhwp]` | HWP 5.x 바이너리 → HWPX. 기본 python 엔진은 글자·문단·테두리·글머리표·표 안의 표·그림·각주·쪽번호·줄바꿈·용지 여백을 보존하고, 옮기지 못한 내용을 `report`에 종류별 개수로 남깁니다. rhwp는 Node.js 폴백 |

### 편집 — 텍스트·양식

| 커맨드 | 설명 |
|--------|------|
| `replace <src> <dst> --map map.json` | 문구 교체. 한컴이 한 문장을 여러 조각으로 나눠 저장하거나 줄바꿈·탭 요소 뒤에 있어도 매칭하며, 머리말·각주·글상자·중첩 표 안까지 바꿉니다 |
| `fill <src> --analyze` | 채울 수 있는 항목 목록 — 라벨 옆/아래 빈 셀, 안내문이 든 셀, 체크박스, 괄호 빈칸, `라벨: 값` 문단, 누름틀 |
| `fill <src> <dst> --values v.json [--cells c.json]` | 양식 채우기(여러 섹션 가능). 라벨은 공백·괄호를 무시하고 매칭하고, 채운 뒤 다시 읽어 `verified`로 확인 |
| `add-para <src> <dst> --after "기준 문구" --text "새 문단"` | 기준 문단 뒤에 문단 추가(스타일 상속) |

### 편집 — 표

| 커맨드 | 설명 |
|--------|------|
| `set-cell <src> <dst> --table N --row R --col C --text T` | 셀 텍스트 설정 |
| `add-row <src> <dst> --table N --cells cells.json` | 행 추가(마지막 행 복제로 스타일 유지) |
| `add-col <src> <dst> --table N --cells cells.json [--at K]` | 열 추가 |
| `del-row <src> <dst> --table N --row R` | 행 삭제 |
| `merge-cells <src> <dst> --table N --row R --col C --row2 R2 --col2 C2` | 사각 범위 셀 병합 |
| `set-cell-style <src> <dst> --table N --row R --col C [--row2 --col2] [--bg RRGGBB\|none] [--border solid\|none\|dash\|double\|dot] [--width "0.12 mm"]` | 셀(범위) 배경색·테두리 |

### 편집 — 서식·개체

| 커맨드 | 설명 |
|--------|------|
| `set-text-style <src> <dst> [--after 문구\|--para N] [--bold] [--italic] [--underline] [--color RRGGBB] [--size PT]` | 대상 문단의 글자 서식 |
| `set-para-style <src> <dst> [--after\|--para] [--align left\|center\|right\|justify] [--line-spacing N]` | 대상 문단의 정렬·줄간격 |
| `set-page <src> <dst> [--orientation portrait\|landscape] [--size a4\|a3\|b5\|letter] [--margin-mm N]` | 용지·방향·여백 |
| `set-columns <src> <dst> --count N [--gap-mm N]` / `page-break <src> <dst> --after 문구 [--off]` | 다단 / 쪽 나누기 |
| `set-header` · `set-footer <src> <dst> --text T [--align]` / `remove-header` · `remove-footer` | 머리말·꼬리말 |
| `set-pagenum <src> <dst> [--where header\|footer] [--align]` | 자동 쪽번호 |
| `insert-image <src> <dst> --image f.png [--after\|--para] [--width-mm] [--height-mm]` | 이미지 삽입 (PNG/JPEG) |
| `list-images <file>` / `resize-image` / `replace-image` / `delete-image` (`--index N`) | 이미지 목록·크기·교체·삭제 |

### 검수

| 커맨드 | 설명 |
|--------|------|
| `fix-borders <src> <dst>` | `check`가 검출한 글자 테두리 버그 수리 (header.xml만 변경) |
| `lint <file> [--doc-type gonmun\|bogo]` | 공문서 표기 검수 — 날짜(끝 온점 포함)·시간(24:00, `13 : 20`)·금액(`금 N원`) 표기, 붙임·`끝.`·단독 붙임 번호, 항목 기호 체계·단독 하위 항목, 쌍점 띄어쓰기. `gonmun`은 수신·발신명의·시행·공개 구분 유무, `bogo`는 개조식 종결어미를 더 봅니다. **안내용이며 종료 코드를 바꾸지 않습니다**(파일 오류만 exit 2) |

---

## 자주 쓰는 흐름

### 마크다운으로 보고서 만들기

```bash
python3 scripts/hwpx.py new 사업계획.md -o 사업계획.hwpx --theme report
```

테마는 네 가지입니다. 같은 마크다운이 테마에 따라 다른 글꼴·크기·색·목록 기호·표 선으로 나옵니다.

| 테마 | 글꼴 (본문 / 제목) | 본문 | 제목 | 장 제목(`##`) | 목록 기호 | 표 |
|------|---------------------|------|------|---------------|-----------|-----|
| `base` (기본) | 함초롬바탕 / 함초롬돋움 | 11pt 160% | 20pt 남색 가운데 | 14pt 남색 + 회색 밑선 | • - · / 1. 1) (1) | 연회색 머리글, 회색 안쪽 선, 위·아래 0.4mm 검정 선 |
| `gonmun` (공문) | 휴먼명조 / HY헤드라인M | 15pt 160% | 20pt 가운데 | 15pt 굵게 | □ ○ - · / 1. 가. 1) 가) | 머리글 배경 없음, 위·아래 0.4mm 굵은 선 |
| `report` (보고서) | 휴먼명조 / HY헤드라인M | 15pt 160% | 22pt 남색 + 밑줄 바 | **Ⅰ·Ⅱ 번호 칩** (남색 번호 칸 + 밑선) | □ ○ - · / 1. 가. 1) 가) | 연남색 머리글, 위·아래 남색 굵은 선 |
| `modern` (현대) | 맑은 고딕 | 11pt 170% 왼쪽 정렬 | 24pt 왼쪽 + 파란 밑선 | 14pt 파랑 | • – · / 1. 1) (1) | 연회색 머리글, 회색 선 |

`report`·`gonmun` 테마는 꼬리말 가운데 쪽번호를 기본으로 넣습니다(`page_number: none`으로 끔). 표 안 글자는 모든 테마에서 제목 글꼴(돋움 계열)을 쓰고 셀 여백은 한글 기본값(좌우 1.8mm)이며, 본문은 한글 글자 단위 줄나눔이라 양쪽정렬에서 단어 사이가 벌어지지 않습니다. 공통으로 목록은 내어쓰기(둘째 줄이 기호 뒤에 정렬)이고, 표는 열 폭을 내용 길이에 비례해 나누며 짧은 값만 있는 열은 가운데·긴 글은 왼쪽 정렬, 긴 셀이 있는 행은 높이를 늘립니다. `report` 테마의 `## 1. 개요`, `## Ⅲ 추진 계획`, `## 제2장 ...`은 번호를 칩에 넣고, 번호가 없으면 순서대로 Ⅰ, Ⅱ, …를 붙입니다. YAML 머리말의 `subtitle:`, `author:`, `date:`는 제목 아래 회색 줄로, 그림의 `![설명](...)` 설명은 캡션으로 들어갑니다. HY헤드라인M·휴먼명조·맑은 고딕이 없는 환경에서는 한컴이 대체 글꼴로 보여 줍니다.

지원 문법은 `#`~`######` 제목, `-`/`*` 불릿과 `1.` 번호 목록(2칸 들여쓰기마다 한 단계, 3단계까지), GitHub 표, `> 인용`, ``` 코드 블록, `---`(다음 블록 앞에서 쪽 나눔), `![설명](그림.png)`(.md 기준 상대 경로, 본문 폭을 넘으면 축소), 맨 앞 YAML 머리말(`title:`·`subtitle:`·`author:`·`date:`·`header:`·`footer:`·`page_number: footer-center|header-right|none`), `[글자](https://…)` 하이퍼링크, `[^1]` 각주(본문 어디든 `[^1]: 각주 내용` 줄로 정의), 빈 줄로 나뉘는 문단입니다. `**굵게**`와 `` `코드` ``는 별도 글자 서식으로 들어갑니다. `author:`는 문서 정보의 작성자로, 생성 시각은 CreatedDate/ModifiedDate로 기록됩니다. 모든 테마가 한컴 표준 스타일 23종(바탕글·본문·개요 1~10·쪽 번호·머리말·각주·미주·메모·차례·캡션)을 갖습니다.

### 받은 양식 채우기

```bash
# 1) 채울 항목 확인
python3 scripts/hwpx.py fill 신청서.hwpx --analyze
# → {"targets": [{"key": "성명", "kind": "label-cell", ...}, {"key": "동의", "kind": "checkbox", ...}]}

# 2) key에 값만 매핑
echo '{"성명": "홍길동", "연락처": "010-1234-5678", "동의": true}' > values.json

# 3) 채우고 검증
python3 scripts/hwpx.py fill 신청서.hwpx 제출.hwpx --values values.json
python3 scripts/hwpx.py guard 제출.hwpx --reference 신청서.hwpx
```

출력의 `unmatched`가 비어 있어야 완료입니다. 남아 있으면 `--analyze`가 알려준 key와 철자를 맞춰 다시 실행합니다.

### 기존 문서의 문구 바꾸기

```bash
echo '{"2025년도": "2026년도", "○○기관": "코어닷투데이"}' > map.json
python3 scripts/hwpx.py replace 원본.hwpx 결과.hwpx --map map.json

# 원문 잔재·필수 키워드·분량 증가까지 확인
echo '{"require": ["코어닷투데이"], "forbid": ["○○기관"]}' > rules.json
python3 scripts/hwpx.py guard 결과.hwpx --reference 원본.hwpx --rules rules.json
```

### 받은 .hwp 다루기

```bash
python3 scripts/hwpx.py from-hwp 공고문.hwp -o 공고문.hwpx   # 원본은 그대로 둡니다
python3 scripts/hwpx.py extract 공고문.hwpx                  # 내용 확인
python3 scripts/hwpx.py lint 공고문.hwpx                     # 표기 검수
```

`.hwp` 원본을 직접 읽거나 고치지는 않습니다. 변환은 사용자가 명시적으로 요청할 때만 수행하며, 결과는 항상 별도 `.hwpx` 파일입니다.

변환 결과 JSON의 `report`를 확인하세요. python 엔진은 `unconverted`(변환기가 아직 옮기지 않는 내용)와 `dropped`(HWPX에 자리가 없는 데이터)를 종류별 개수로 보고하며, 둘 다 비어 있으면 서식이 그대로 옮겨진 것입니다. `damaged`(깨진 컨트롤 문자·짧은 문단 글·레코드 단계 건너뜀 등 손상 징후)가 비어 있지 않으면 원본 파일 일부가 손상돼 내용이 빠졌을 수 있습니다. 암호·배포용·DRM 문서는 `[hwp5-password]` 같은 코드로 즉시 실패합니다.

두 엔진의 보존 범위 (실물 공문·보고서·양식 11건 비교):

| 항목 | python 엔진 (기본) | rhwp 엔진 (폴백) |
|------|------|------|
| 글자·문단·테두리 모양 (charPr/paraPr/borderFill) | 원본 개수 그대로 | 원본 개수 그대로 |
| 글머리표 정의 (hh:bullet) | 보존 | 누락 (문단의 참조만 남음) |
| 용지 크기·여백 | 원본 값 | 기본값으로 바뀌던 것을 원본 값으로 복원 |
| 표 안의 표·그림·각주·OLE | 보존 | 누락 |
| 쪽번호·필드 컨트롤·형광펜·셀 안 줄바꿈 | 보존 | 누락 또는 텍스트로 합쳐짐 |

---

## 설계 원칙

**바이트 보존.** 편집은 ZIP을 통째로 다시 쓰지 않습니다. 변경된 XML 파트만 교체하고 나머지 엔트리는 로컬 헤더와 압축 바이트까지 원본 그대로 복사합니다. `guard --reference`로 이를 검사할 수 있고, 아무것도 고치지 않은 재작성은 원본과 완전히 동일한 파일을 만듭니다.

**눈으로 확인.** `render`는 동봉한 rhwp 렌더러로 쪽을 SVG/PNG로 그립니다. 글자 폭을 근사하므로 줄바꿈 위치가 한컴과 조금 다를 수 있고 문단 테두리·각주 배치는 단순화되지만, 표 폭·여백·제목 체계·목록 들여쓰기 같은 레이아웃 문제를 한컴 없이 잡아낼 수 있습니다. 최종 확인은 한컴오피스에서 합니다.

**게이트 우선.** XML이 유효해도 한컴이 문서를 못 여는 경우가 있습니다. `check`는 구조 검증에 더해 실제로 겪었던 사고 패턴(줄 배치 캐시 불일치로 인한 손상 경고, 글자마다 테두리가 생기는 charPr 버그, 세로쓰기 오변환, 매니페스트와 어긋난 이미지 참조)을 잡아냅니다. 편집 커맨드는 이 게이트를 자동으로 통과해야 결과를 내놓습니다.

**클린룸.** 모든 코드는 OWPML(KS X 6101) 표준과 실제 한컴 문서 관찰을 근거로 직접 작성했습니다. 외부 컴포넌트는 HWP 변환용 두 가지(`vendor/pyhwpx_hwp5/` python-hwpx HWP5 리더 포팅본 Apache-2.0, `vendor/rhwp/` @rhwp/core WASM MIT)뿐이며 각 라이선스와 함께 동봉하고 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 고지했습니다.

**템플릿은 생성기로만.** `templates/`의 파일은 손으로 고치지 않습니다. `scripts/dev/gen_templates.py`의 `THEMES` 표(글꼴·크기·색·선·기호)를 수정해 재실행하며, 테스트가 생성 결과의 재현성을 확인합니다. 네 테마는 같은 스타일 ID 배치를 쓰므로 렌더러는 테마를 구분하지 않습니다.

---

## 알려진 한계 (v1)

- `fill`을 제외한 편집 커맨드는 **첫 번째 섹션**(`Contents/section0.xml`)만 대상으로 합니다(`replace`는 그 섹션 안의 머리말·각주·글상자·중첩 표까지 포함). 다중 섹션 문서의 나머지 섹션은 읽기·분석·fill만 가능합니다.
- **병합 셀이 있는 표**는 좌표 계산의 안전을 위해 행·열 추가/삭제를 거부합니다.
- 표 안에 중첩된 표의 셀은 좌표로 지정할 수 없습니다(`replace`로는 바뀝니다).
- `replace`와 체크박스·괄호 채우기는 문자열 단위라, 같은 문구가 여러 곳에 있으면 모두 바뀝니다.
- 이미지는 PNG와 JPEG만 지원합니다.
- 각주·미주·하이퍼링크·책갈피·도형·차트의 생성은 지원하지 않습니다(읽기는 각주·글상자 텍스트까지).
- 편집 산출물은 `check`를 통과해야 요청한 파일명으로 만들어집니다. 실패하면 `<이름>.rejected.hwpx`만 남습니다.
- `.hwp`로 저장하는 기능은 없습니다. `.hwpx`로 만든 뒤 한글에서 다른 이름으로 저장하세요.
- `lint`는 안내 도구입니다. 규칙은 행정업무운영 편람의 표기 원칙을 정리한 것이며(`references/gonmun-rules.md`), 판단은 사용자가 합니다.
- 셀 넘침(`cell-overflow-risk`)은 글자 크기·셀 크기 기반 **추정**이라 실제 렌더링과 다를 수 있습니다. 경고일 뿐 차단하지 않습니다.
- `guard`의 `unchanged_ratio`는 출력의 긴 줄을 **중복 없이 고유하게** 센 뒤 그중 레퍼런스에도 그대로 있는 비율입니다. 같은 문장이 여러 번 반복돼도 한 번만 집계됩니다.

---

## 개발

```bash
python3 -m pytest tests/ -v          # 1개는 HWPX_TEST_HWP 실물 .hwp 환경 필요
python3 scripts/dev/gen_templates.py # 테마 템플릿 재생성 (base, gonmun, report, modern)
```

`check`는 구조 오류 외에 한컴 저장본과 어긋나는 순서도 경고로 알립니다: `lineseg-not-last`(linesegarray 뒤에 run), `secpr-ctrl-order`(머리말/꼬리말 ctrl이 colPr보다 앞), `field-spans-paragraphs`(문단을 넘는 누름틀·필드). `lint`는 날짜·시간·금액·붙임·끝 표기 외에 물결표 붙여쓰기, 요일 괄호, 법령명 낫표, 자주 틀리는 띄어쓰기(`50여명`→`50여 명`, `제 4차`→`제4차` 등)도 짚습니다.

HWP 변환 테스트는 동봉 픽스처(`tests/fixtures/labor_template.hwp`)로 python 엔진을 검사하고, rhwp 경로는 Node.js가 없으면 건너뜁니다. 다른 `.hwp` 파일로 검증하려면:

```bash
HWPX_TEST_HWP=/경로/샘플.hwp python3 -m pytest tests/test_convert.py -v
```

### 문서

| 파일 | 내용 |
|------|------|
| [SKILL.md](SKILL.md) | Claude 스킬 진입점 — 워크플로우 의사결정 트리와 필수 규칙 |
| [references/owpml-format.md](references/owpml-format.md) | OWPML 패키지 구조, 네임스페이스, HWPUNIT 단위, 필수 불변식 |
| [references/base-template-styles.md](references/base-template-styles.md) | 테마 템플릿 공통 스타일 ID 맵 (charPr/paraPr/borderFill)과 테마별 값 |
| [references/gonmun-rules.md](references/gonmun-rules.md) | 공문서 검수 규칙 |
| [docs/hancom-verification.md](docs/hancom-verification.md) | 한컴오피스 실물 검증 절차와 기록 |
| `docs/superpowers/specs/`, `docs/superpowers/plans/` | 설계 스펙과 단계별 구현 계획 |

### 구조

```
core/           # 순수 stdlib 코어
  package.py    #   ZIP 패키지 IO (바이트 보존 교체)
  owpml.py      #   OWPML 요소 빌더
  markdown.py   #   마크다운 파서·렌더러
  edit.py       #   섹션 편집 엔진
  header.py     #   스타일(charPr/paraPr) 복제·추가
  images.py     #   이미지 판독·hp:pic 생성
  analyze.py    #   텍스트 추출·구조 분석·양식 타겟 탐지
  fill.py       #   양식 채우기
  guards.py     #   validate / check / guard
  lint.py       #   공문서 표기 검수
  convert.py    #   HWP→HWPX (python 엔진 우선, rhwp 폴백 + 용지 설정 복원)
  render.py     #   쪽 미리보기 (rhwp SVG/HTML, macOS PNG)
scripts/hwpx.py # 단일 CLI 진입점
templates/      # base, gonmun, report, modern 테마 (생성기 산출물)
vendor/pyhwpx_hwp5/  # python-hwpx HWP5 리더의 stdlib 포팅본 (Apache-2.0)
vendor/rhwp/    # @rhwp/core WASM (MIT, 변환 폴백 + 쪽 미리보기 렌더러)
```

---

## 라이선스

MIT — [LICENSE](LICENSE) 참조. 외부 컴포넌트는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)를 참조하세요.
