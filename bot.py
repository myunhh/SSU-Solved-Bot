import discord
from discord.ext import commands
import asyncio
import os
import sys

import config
from database.db import init_db

COGS = [
    "cogs.welcome",
    "cogs.boj",
    "cogs.utils",
]

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)




@bot.event
async def on_ready():
    await init_db()
    print(f"✅ {bot.user} 로그인 완료!")
    print(f"   서버 수: {len(bot.guilds)}")
    try:
        synced = await bot.tree.sync()
        print(f"   슬래시 커맨드 {len(synced)}개 동기화 완료")
    except Exception as e:
        print(f"   슬래시 커맨드 동기화 실패: {e}")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ 권한이 없습니다.", delete_after=5)
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ 해당 멤버를 찾을 수 없습니다.", delete_after=5)
    else:
        raise error


async def load_cogs():
    for cog in COGS:
        try:
            await bot.load_extension(cog)
            print(f"  📦 {cog} 로드 완료")
        except Exception as e:
            print(f"  ❌ {cog} 로드 실패: {e}")


async def main():
    if not config.BOT_TOKEN:
        print("❌ BOT_TOKEN이 설정되어 있지 않습니다. .env 파일을 확인해주세요.")
        sys.exit(1)

    async with bot:
        await load_cogs()
        await bot.start(config.BOT_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
