import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GUILD_ID = int(os.getenv("GUILD_ID", "0"))
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0"))
WELCOME_ROLE_ID = int(os.getenv("WELCOME_ROLE_ID", "0"))
ANNOUNCEMENT_CHANNEL_ID = int(os.getenv("ANNOUNCEMENT_CHANNEL_ID", "0"))
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))
ATTENDANCE_CHANNEL_ID = int(os.getenv("ATTENDANCE_CHANNEL_ID", "0"))

# 포인트 설정
POINTS_PER_MESSAGE = 1       # 메시지당 포인트
POINTS_COOLDOWN_SECONDS = 60 # 포인트 쿨다운 (초)
POINTS_ATTENDANCE_BONUS = 10 # 출석 보너스 포인트

# 경고 설정
MAX_WARNINGS = 3             # 최대 경고 횟수 (초과 시 kick)

# DB 경로
DB_PATH = "database/ssu_bot.db"
