import discord
from discord.ext import commands
from discord import app_commands


HELP_CATEGORIES = {
    "👋 환영 시스템": [
        ("`/환영설정`", "환영 채널과 역할을 설정합니다 (관리자 전용)"),
    ],
    "🏆 BOJ / solved.ac": [
        ("`/백준등록`", "백준 아이디를 등록합니다"),
        ("`/랭크`", "멤버의 solved.ac 정보를 조회합니다"),
        ("`/리더보드`", "서버 멤버의 solved.ac 랭킹을 표시합니다"),
        ("`/문제추천`", "랜덤 문제를 추천합니다 (티어 지정 가능)"),
    ],
}


class Utils(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="도움말", description="SSU Solved Bot의 모든 기능을 확인합니다")
    @app_commands.describe(카테고리="특정 카테고리 도움말 (선택사항)")
    async def help(self, interaction: discord.Interaction, 카테고리: str = None):
        if 카테고리:
            target = None
            for cat_name in HELP_CATEGORIES:
                if 카테고리.lower() in cat_name.lower():
                    target = cat_name
                    break
            if target is None:
                await interaction.response.send_message(
                    f"❌ `{카테고리}` 카테고리를 찾을 수 없습니다.", ephemeral=True
                )
                return
            embed = discord.Embed(
                title=f"📖 도움말 — {target}",
                color=discord.Color.blurple()
            )
            for cmd, desc in HELP_CATEGORIES[target]:
                embed.add_field(name=cmd, value=desc, inline=False)
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="🤖 SSU Solved Bot — 도움말",
            description="대학교 소모임을 위한 종합 관리 봇입니다.\n아래 카테고리별 명령어를 확인하세요!",
            color=discord.Color.blurple()
        )
        for category, cmds in HELP_CATEGORIES.items():
            cmd_list = "\n".join(f"{cmd} — {desc}" for cmd, desc in cmds)
            embed.add_field(name=category, value=cmd_list, inline=False)
        embed.set_footer(text="SSU Solved Bot • /도움말 [카테고리] 로 세부 조회 가능")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="봇정보", description="SSU Solved Bot 정보를 확인합니다")
    async def botinfo(self, interaction: discord.Interaction):
        bot = interaction.client
        embed = discord.Embed(
            title="🤖 SSU Solved Bot",
            description="대학교 소모임 관리 봇",
            color=discord.Color.blurple()
        )
        embed.set_thumbnail(url=bot.user.display_avatar.url)
        embed.add_field(name="🏓 지연 시간", value=f"{round(bot.latency * 1000)}ms", inline=True)
        embed.add_field(name="🏠 서버 수", value=f"{len(bot.guilds)}개", inline=True)
        embed.add_field(name="👥 멤버 수", value=f"{interaction.guild.member_count}명", inline=True)
        embed.add_field(name="📚 라이브러리", value="discord.py 2.x", inline=True)
        embed.set_footer(text="SSU Solved Bot | 도움말: /도움말")
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Utils(bot))
