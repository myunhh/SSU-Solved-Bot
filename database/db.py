import aiosqlite
import config

DB_PATH = config.DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS boj_users (
            guild_id    INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            boj_id      TEXT    NOT NULL,
            tier        INTEGER DEFAULT 0,
            solved      INTEGER DEFAULT 0,
            updated_at  TEXT    DEFAULT (datetime('now', 'localtime')),
            PRIMARY KEY (guild_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS warnings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id    INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            moderator_id INTEGER NOT NULL,
            reason      TEXT    NOT NULL,
            created_at  TEXT    DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id    INTEGER NOT NULL,
            title       TEXT    NOT NULL,
            description TEXT,
            event_date  TEXT    NOT NULL,
            reminded    INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id    INTEGER NOT NULL,
            session_id  TEXT    NOT NULL,
            user_id     INTEGER NOT NULL,
            checked_at  TEXT    DEFAULT (datetime('now', 'localtime')),
            UNIQUE(session_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS attendance_sessions (
            session_id  TEXT    PRIMARY KEY,
            guild_id    INTEGER NOT NULL,
            channel_id  INTEGER NOT NULL,
            message_id  INTEGER,
            closed      INTEGER DEFAULT 0,
            created_at  TEXT    DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS points (
            guild_id    INTEGER NOT NULL,
            user_id     INTEGER NOT NULL,
            points      INTEGER DEFAULT 0,
            last_message TEXT,
            PRIMARY KEY (guild_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id            INTEGER PRIMARY KEY,
            welcome_channel_id  INTEGER DEFAULT 0,
            welcome_role_id     INTEGER DEFAULT 0,
            log_channel_id      INTEGER DEFAULT 0,
            announce_channel_id INTEGER DEFAULT 0,
            attend_channel_id   INTEGER DEFAULT 0
        );
        """)
        await db.commit()


# ── BOJ 관련 ─────────────────────────────────────────────────────────────

async def upsert_boj_user(guild_id: int, user_id: int, boj_id: str, tier: int, solved: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO boj_users (guild_id, user_id, boj_id, tier, solved, updated_at)
            VALUES (?, ?, ?, ?, ?, datetime('now', 'localtime'))
            ON CONFLICT(guild_id, user_id) DO UPDATE SET
                boj_id=excluded.boj_id,
                tier=excluded.tier,
                solved=excluded.solved,
                updated_at=excluded.updated_at
        """, (guild_id, user_id, boj_id, tier, solved))
        await db.commit()


async def get_boj_user(guild_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT boj_id, tier, solved, updated_at FROM boj_users WHERE guild_id=? AND user_id=?",
            (guild_id, user_id)
        ) as cursor:
            return await cursor.fetchone()


async def get_boj_leaderboard(guild_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, boj_id, tier, solved FROM boj_users WHERE guild_id=? ORDER BY tier DESC, solved DESC LIMIT ?",
            (guild_id, limit)
        ) as cursor:
            return await cursor.fetchall()


# ── 경고 관련 ─────────────────────────────────────────────────────────────

async def add_warning(guild_id: int, user_id: int, mod_id: int, reason: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO warnings (guild_id, user_id, moderator_id, reason) VALUES (?, ?, ?, ?)",
            (guild_id, user_id, mod_id, reason)
        )
        await db.commit()


async def get_warnings(guild_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, moderator_id, reason, created_at FROM warnings WHERE guild_id=? AND user_id=? ORDER BY created_at",
            (guild_id, user_id)
        ) as cursor:
            return await cursor.fetchall()


async def count_warnings(guild_id: int, user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM warnings WHERE guild_id=? AND user_id=?",
            (guild_id, user_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def clear_warnings(guild_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM warnings WHERE guild_id=? AND user_id=?", (guild_id, user_id))
        await db.commit()


# ── 일정 관련 ─────────────────────────────────────────────────────────────

async def add_event(guild_id: int, title: str, description: str, event_date: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO events (guild_id, title, description, event_date) VALUES (?, ?, ?, ?)",
            (guild_id, title, description, event_date)
        )
        await db.commit()
        return cursor.lastrowid


async def get_events(guild_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, title, description, event_date FROM events WHERE guild_id=? AND event_date >= date('now') ORDER BY event_date",
            (guild_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_upcoming_events(guild_id: int):
    """D-1 리마인더용: 내일 열리는 이벤트"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT id, title, description, event_date FROM events
               WHERE guild_id=? AND reminded=0
               AND event_date = date('now', '+1 day')""",
            (guild_id,)
        ) as cursor:
            return await cursor.fetchall()


async def mark_event_reminded(event_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE events SET reminded=1 WHERE id=?", (event_id,))
        await db.commit()


async def delete_event(event_id: int, guild_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM events WHERE id=? AND guild_id=?", (event_id, guild_id))
        await db.commit()


# ── 출석 관련 ─────────────────────────────────────────────────────────────

async def create_attendance_session(session_id: str, guild_id: int, channel_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO attendance_sessions (session_id, guild_id, channel_id) VALUES (?, ?, ?)",
            (session_id, guild_id, channel_id)
        )
        await db.commit()


async def update_session_message(session_id: str, message_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE attendance_sessions SET message_id=? WHERE session_id=?", (message_id, session_id))
        await db.commit()


async def close_session(session_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE attendance_sessions SET closed=1 WHERE session_id=?", (session_id,))
        await db.commit()


async def mark_attendance(session_id: str, guild_id: int, user_id: int) -> bool:
    """Returns True if newly checked, False if already checked."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO attendance (guild_id, session_id, user_id) VALUES (?, ?, ?)",
                (guild_id, session_id, user_id)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def get_attendance_list(session_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, checked_at FROM attendance WHERE session_id=?", (session_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_user_attendance_count(guild_id: int, user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM attendance WHERE guild_id=? AND user_id=?",
            (guild_id, user_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_total_sessions(guild_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT COUNT(*) FROM attendance_sessions WHERE guild_id=? AND closed=1",
            (guild_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


# ── 포인트 관련 ───────────────────────────────────────────────────────────

async def add_points(guild_id: int, user_id: int, amount: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO points (guild_id, user_id, points) VALUES (?, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET points = points + excluded.points
        """, (guild_id, user_id, amount))
        await db.commit()


async def get_points(guild_id: int, user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT points FROM points WHERE guild_id=? AND user_id=?",
            (guild_id, user_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_last_message_time(guild_id: int, user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT last_message FROM points WHERE guild_id=? AND user_id=?",
            (guild_id, user_id)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None


async def update_last_message_time(guild_id: int, user_id: int, timestamp: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO points (guild_id, user_id, points, last_message) VALUES (?, ?, 0, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET last_message=excluded.last_message
        """, (guild_id, user_id, timestamp))
        await db.commit()


async def get_points_leaderboard(guild_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT user_id, points FROM points WHERE guild_id=? ORDER BY points DESC LIMIT ?",
            (guild_id, limit)
        ) as cursor:
            return await cursor.fetchall()


# ── 서버 설정 ─────────────────────────────────────────────────────────────

async def get_guild_settings(guild_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT * FROM guild_settings WHERE guild_id=?", (guild_id,)
        ) as cursor:
            return await cursor.fetchone()


async def upsert_guild_setting(guild_id: int, **kwargs):
    cols = list(kwargs.keys())
    vals = list(kwargs.values())
    set_clause = ", ".join(f"{c}=excluded.{c}" for c in cols)
    col_clause = ", ".join(cols)
    placeholder = ", ".join("?" for _ in cols)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"""
            INSERT INTO guild_settings (guild_id, {col_clause}) VALUES (?, {placeholder})
            ON CONFLICT(guild_id) DO UPDATE SET {set_clause}
        """, [guild_id] + vals)
        await db.commit()
