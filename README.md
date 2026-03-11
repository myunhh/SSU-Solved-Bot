# 🤖 SSU Solved Bot

대학교 소모임을 위한 Discord 관리 봇입니다.  
`discord.py 2.x` + SQLite + solved.ac API 기반으로 제작되었습니다.

---

## ✨ 주요 기능

| 카테고리 | 기능 |
|---|---|
| 👋 환영 | 신규 멤버 환영 메시지 + 버튼 역할 부여 |
| 🏆 BOJ | solved.ac 연동, 랭크 조회, 문제 추천, 리더보드 |
| 🛠️ 유틸 | `/도움말`, `/봇정보` |

---

## 🚀 설치 & 실행

### 1. 파이썬 패키지 설치

```bash
pip install -r requirements.txt
```

### 2. `.env` 파일 설정

`.env.example`을 복사해 `.env` 파일을 만들고 값을 채워넣으세요:

```bash
copy .env.example .env
```

```env
BOT_TOKEN=여기에_봇_토큰_입력
GUILD_ID=서버_ID
WELCOME_CHANNEL_ID=환영_채널_ID
WELCOME_ROLE_ID=부여할_역할_ID
LOG_CHANNEL_ID=로그_채널_ID
```

> 💡 **ID 확인 방법**: Discord 설정 → 고급 → 개발자 모드 활성화 후  
> 채널/역할/서버를 우클릭 → **ID 복사**

### 3. Discord Developer Portal 설정

1. [Discord Developer Portal](https://discord.com/developers/applications) 접속
2. 새 Application 생성 → Bot 섹션
3. **Privileged Gateway Intents** 모두 활성화:
   - ✅ Server Members Intent
   - ✅ Message Content Intent
4. Bot 초대 링크 생성 (OAuth2 → URL Generator):
   - Scopes: `bot`, `applications.commands`
   - Bot Permissions: `Administrator` (또는 필요한 권한 선택)

### 4. 봇 실행

```bash
python bot.py
```

---

## 📁 프로젝트 구조

```
ssu-solved-bot/
├── bot.py               # 메인 엔트리포인트
├── config.py            # 환경변수 로더
├── requirements.txt
├── .env                 # (직접 생성) 환경변수 파일
├── .env.example
├── database/
│   └── db.py           # SQLite 헬퍼
└── cogs/
    ├── welcome.py       # 환영 시스템
    ├── boj.py           # BOJ/solved.ac
    └── utils.py         # 도움말/봇정보
```

## 📚 명령어 목록

### 환영 시스템
| 명령어 | 설명 | 권한 |
|---|---|---|
| `/환영설정` | 환영 채널, 역할 설정 | 관리자 |

### BOJ / solved.ac
| 명령어 | 설명 |
|---|---|
| `/백준등록 [아이디]` | 백준 아이디 등록 |
| `/랭크 [@멤버]` | 티어/solved 조회 |
| `/리더보드` | 서버 순위 |
| `/문제추천 [티어?]` | 랜덤 문제 추천 |

---

## 📝 라이선스

MIT License
