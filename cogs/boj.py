import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import random
import database.db as db


TIER_NAMES = {
    0: "Unrated", 1: "Bronze V", 2: "Bronze IV", 3: "Bronze III", 4: "Bronze II", 5: "Bronze I",
    6: "Silver V", 7: "Silver IV", 8: "Silver III", 9: "Silver II", 10: "Silver I",
    11: "Gold V", 12: "Gold IV", 13: "Gold III", 14: "Gold II", 15: "Gold I",
    16: "Platinum V", 17: "Platinum IV", 18: "Platinum III", 19: "Platinum II", 20: "Platinum I",
    21: "Diamond V", 22: "Diamond IV", 23: "Diamond III", 24: "Diamond II", 25: "Diamond I",
    26: "Ruby V", 27: "Ruby IV", 28: "Ruby III", 29: "Ruby II", 30: "Ruby I",
}

TIER_EMOJIS = {
    0: "⬜", 1: "🟤", 6: "⬛", 11: "🟡", 16: "🟢", 21: "💠", 26: "❤️"
}

TIER_COLORS = {
    0: 0x818386, 1: 0xad5600, 6: 0x435f7a, 11: 0xec9a00,
    16: 0x27e2a4, 21: 0x00b4fc, 26: 0xff0062,
}


def get_tier_name(tier: int) -> str:
    return TIER_NAMES.get(tier, "Unknown")


def get_tier_emoji(tier: int) -> str:
    bracket = (tier // 5) * 5
    return TIER_EMOJIS.get(bracket, "⬜")


def get_tier_color(tier: int) -> int:
    bracket = (tier // 5) * 5
    return TIER_COLORS.get(bracket, 0x818386)


TIER_NAME_TO_ID = {
    "b": 1, "브": 1, "브론즈": 1, "bronze": 1,
    "s": 6, "실": 6, "실버": 6, "silver": 6,
    "g": 11, "골": 11, "골드": 11, "gold": 11,
    "p": 16, "플": 16, "플래티넘": 16, "platinum": 16,
    "d": 21, "다": 21, "다이아": 21, "diamond": 21,
    "r": 26, "루": 26, "루비": 26, "ruby": 26,
}


class BOJ(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def fetch_user(self, boj_id: str):
        url = f"https://solved.ac/api/v3/user/show?handle={boj_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers={"Accept": "application/json"}) as resp:
                if resp.status == 200:
                    return await resp.json()
                return None

    async def fetch_problems_by_tier(self, tier: int, page: int = 1) -> list:
        query = f"tier:{tier} solveable:true"
        url = f"https://solved.ac/api/v3/search/problem?query={query}&page={page}&sort=random"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers={"Accept": "application/json"}) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("items", [])
                return []

    @app_commands.command(name="백준등록", description="solved.ac 백준 아이디를 등록합니다")
    @app_commands.describe(아이디="백준 아이디")
    async def register_boj(self, interaction: discord.Interaction, 아이디: str):
        await interaction.response.defer()
        data = await self.fetch_user(아이디)
        if data is None:
            await interaction.followup.send(f"❌ **{아이디}** 아이디를 solved.ac에서 찾을 수 없습니다.", ephemeral=True)
            return

        tier = data.get("tier", 0)
        solved = data.get("solvedCount", 0)
        await db.upsert_boj_user(interaction.guild.id, interaction.user.id, 아이디, tier, solved)

        embed = discord.Embed(
            title=f"✅ 백준 아이디 등록 완료",
            description=f"{interaction.user.mention}의 백준 아이디가 등록되었습니다.",
            color=get_tier_color(tier)
        )
        embed.add_field(name="🆔 아이디", value=f"[{아이디}](https://www.acmicpc.net/user/{아이디})", inline=True)
        embed.add_field(name="🏆 티어", value=f"{get_tier_emoji(tier)} {get_tier_name(tier)}", inline=True)
        embed.add_field(name="✅ 해결 수", value=f"{solved}문제", inline=True)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="랭크", description="멤버의 solved.ac 정보를 조회합니다")
    @app_commands.describe(멤버="조회할 멤버 (미입력 시 본인)")
    async def rank(self, interaction: discord.Interaction, 멤버: discord.Member = None):
        target = 멤버 or interaction.user
        row = await db.get_boj_user(interaction.guild.id, target.id)
        if row is None:
            await interaction.response.send_message(
                f"❌ {target.display_name}님의 백준 아이디가 등록되어 있지 않습니다. `/백준등록` 명령어를 사용해주세요.",
                ephemeral=True
            )
            return

        await interaction.response.defer()
        boj_id, tier, solved, updated_at = row
        # 최신 정보 갱신
        data = await self.fetch_user(boj_id)
        if data:
            tier = data.get("tier", tier)
            solved = data.get("solvedCount", solved)
            await db.upsert_boj_user(interaction.guild.id, target.id, boj_id, tier, solved)

        embed = discord.Embed(
            title=f"{get_tier_emoji(tier)} {target.display_name}의 solved.ac 정보",
            url=f"https://solved.ac/profile/{boj_id}",
            color=get_tier_color(tier)
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="🆔 백준 아이디", value=f"[{boj_id}](https://www.acmicpc.net/user/{boj_id})", inline=True)
        embed.add_field(name="🏆 티어", value=get_tier_name(tier), inline=True)
        embed.add_field(name="✅ 해결 문제", value=f"{solved}문제", inline=True)
        embed.set_footer(text=f"마지막 업데이트: {updated_at[:10] if updated_at else '알 수 없음'}")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="리더보드", description="서버 멤버의 solved.ac 랭킹을 표시합니다")
    async def leaderboard(self, interaction: discord.Interaction):
        await interaction.response.defer()
        rows = await db.get_boj_leaderboard(interaction.guild.id)
        if not rows:
            await interaction.followup.send("❌ 등록된 멤버가 없습니다. `/백준등록`으로 먼저 등록해주세요.", ephemeral=True)
            return

        embed = discord.Embed(
            title="🏆 SSU Solved 리더보드 (solved.ac 기준)",
            color=discord.Color.gold()
        )
        medals = ["🥇", "🥈", "🥉"]
        for i, (user_id, boj_id, tier, solved) in enumerate(rows):
            member = interaction.guild.get_member(user_id)
            name = member.display_name if member else f"알 수 없음({user_id})"
            prefix = medals[i] if i < 3 else f"`{i+1}.`"
            embed.add_field(
                name=f"{prefix} {name}",
                value=f"{get_tier_emoji(tier)} **{get_tier_name(tier)}** | ✅ {solved}문제 | [{boj_id}](https://solved.ac/profile/{boj_id})",
                inline=False
            )
        embed.set_footer(text="SSU Solved Bot • 리더보드")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="문제추천", description="solved.ac 기준 랜덤 문제를 추천합니다")
    @app_commands.describe(티어="티어 (예: 실버, 골드, 브론즈) — 미입력 시 내 티어 기준")
    async def recommend(self, interaction: discord.Interaction, 티어: str = None):
        await interaction.response.defer()

        target_tier = None
        if 티어:
            key = 티어.strip().lower()
            base = TIER_NAME_TO_ID.get(key)
            if base is None:
                await interaction.followup.send("❌ 올바른 티어를 입력해주세요. (예: 브론즈, 실버, 골드, 플래티넘, 다이아, 루비)", ephemeral=True)
                return
            target_tier = base + random.randint(0, 4)  # 해당 티어 내 랜덤 레벨
        else:
            row = await db.get_boj_user(interaction.guild.id, interaction.user.id)
            if row:
                _, tier, _, _ = row
                target_tier = max(1, tier)
            else:
                target_tier = 9  # 기본: Silver II

        problems = await self.fetch_problems_by_tier(target_tier)
        if not problems:
            await interaction.followup.send(f"❌ 해당 티어(`{get_tier_name(target_tier)}`)의 문제를 불러올 수 없습니다.", ephemeral=True)
            return

        problem = random.choice(problems)
        prob_id = problem.get("problemId")
        title = problem.get("titleKo") or problem.get("title", "제목 없음")
        prob_tier = problem.get("level", target_tier)

        embed = discord.Embed(
            title=f"🎯 문제 추천: {title}",
            url=f"https://www.acmicpc.net/problem/{prob_id}",
            description=f"**문제 번호**: `{prob_id}`\n**티어**: {get_tier_emoji(prob_tier)} {get_tier_name(prob_tier)}",
            color=get_tier_color(prob_tier)
        )
        embed.set_footer(text="문제 풀고 solved.ac에 기록해보세요! 💪")
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(BOJ(bot))
