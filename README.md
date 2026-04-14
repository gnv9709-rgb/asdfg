# 경제뉴스 카드뉴스 자동 생성기

국내 경제 뉴스를 RSS 에서 가져와 Claude 로 요약하고, 인스타그램용
**4:5 (1080 x 1350)** 카드뉴스 시리즈를 자동으로 만든다.

하나의 뉴스당 다음과 같은 시리즈가 만들어진다.

1. **표지 카드** – 헤드라인 + 부제 + 날짜 태그
2. **본문 카드 × N** – Claude 가 뽑은 핵심 포인트 (기본 3장)
3. **마무리 카드** – 한 줄 인사이트 + 출처

## 구조

```
src/
├── config.py          # 사이즈, 색상, 경로, 환경변수
├── fonts.py           # Pretendard 폰트 자동 다운로드/캐시 (release zip)
├── fetch_news.py      # RSS → NewsItem 리스트 (+본문 크롤)
├── summarize.py       # Claude 호출 → CardCopy (headline / bullets / takeaway)
├── card_generator.py  # Pillow 렌더러 (cover / body / outro)
├── export.py          # zip 묶음 + 콘택트 시트 미리보기
├── main.py            # CLI 진입점
└── smoke_test.py      # 오프라인 스모크 테스트 (mock 데이터)
assets/fonts/          # Pretendard TTF 캐시 (첫 실행 시 자동 생성)
output/                # 생성된 PNG (뉴스별 하위 폴더)
```

## 설치

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 설정

`.env.example` 을 복사해 `.env` 로 만들고 값을 채운다.

```bash
cp .env.example .env
```

| 변수 | 설명 |
| --- | --- |
| `ANTHROPIC_API_KEY` | Claude API 키 (필수) |
| `CLAUDE_MODEL` | 기본 `claude-haiku-4-5-20251001` |
| `RSS_URL` | 기본 `https://rss.hankyung.com/feed/economy.xml` (한국경제) |
| `NEWS_COUNT` | 한 번 실행 시 만들 뉴스 수 (기본 3) |

> 네이버 뉴스는 공식 RSS 피드를 공개하지 않아 기본값은 한국경제 RSS 로
> 설정돼 있다. `RSS_URL` 에 매일경제, 연합뉴스 경제, 구글 뉴스 검색 RSS 등
> 어떤 피드든 넣을 수 있다.

## 실행

```bash
# .env 의 기본값대로 실행
python -m src.main

# 5 건 생성, RSS 직접 지정
python -m src.main --count 5 --rss https://rss.hankyung.com/feed/economy.xml

# Claude 호출 없이 레이아웃만 확인 (API 비용 0)
python -m src.main --dry-run

# 본문 크롤링을 생략 (RSS 요약만으로 카피 생성)
python -m src.main --no-body

# 시리즈마다 zip 묶음과 콘택트 시트 미리보기도 함께 생성
python -m src.main --zip --preview
```

실행하면 다음과 같이 저장된다.

```
output/
├── 20260414_150713_<제목slug>/
│   ├── 01.png    # 표지
│   ├── 02.png    # 본문 1/3
│   ├── 03.png    # 본문 2/3
│   ├── 04.png    # 본문 3/3
│   └── 05.png    # 마무리
├── 20260414_150713_<제목slug>.zip          # --zip
└── 20260414_150713_<제목slug>_preview.png  # --preview (가로 스트립)
```

### 오프라인 스모크 테스트

RSS/Claude 없이 Pillow 렌더링만 점검하고 싶다면 mock 데이터로 동작하는
스모크 테스트 스크립트가 있다. (Pretendard 폰트는 최초 1회만 다운로드)

```bash
python -m src.smoke_test
```

카드 5장 + zip + 콘택트 시트 미리보기까지 한 번에 생성돼 `output/` 밑에
떨어진다.

## 커스터마이즈 포인트

| 하고 싶은 것 | 수정 파일 |
| --- | --- |
| 색상, 폰트 크기, 여백 변경 | `src/config.py` |
| 카드 레이아웃 자체 변경 | `src/card_generator.py` 의 `render_*_card` |
| 요약 톤/길이/문체 변경 | `src/summarize.py` 의 `_SYSTEM_PROMPT`, `_build_user_prompt` |
| 새 언론사 파서 추가 | `src/fetch_news.py` 의 `_fetch_article_body` selectors |
| 본문 카드 장수 | `src/config.py` 의 `BODY_CARDS_PER_STORY` |

## 다음 단계 아이디어

- 시리즈를 하나의 이미지 세트 ZIP 으로 export
- 인스타그램/스레드 그래프 API 로 직접 업로드
- 당일 Top-N 경제 뉴스를 한 세트로 묶는 "데일리 브리핑" 모드
- 본문 크롤러를 언론사별 플러그인 구조로 리팩터링
