import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timezone
import database.db as db
import config


class Points(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        guild_id = message.guild.id
        user_id = message.author.id
        now_str = datetime.now(timezone.utc).isoformat()

        last = await db.get_last_message_time(guild_id, user_id)
        if last:
            last_dt = datetime.fromisoformat(last)
            diff = (datetime.now(timezone.utc) - last_dt).total_seconds()
            if diff < config.POINTS_COOLDOWN_SECONDS:
                return

        await db.add_points(guild_id, user_id, config.POINTS_PER_MESSAGE)
        await db.update_last_message_time(guild_id, user_id, now_str)

    @app_commands.command(name="포인트", description="멤버의 활동 포인트를 조회합니다")
    @app_commands.describe(멤버="조회할 멤버 (미입력 시 본인)")
    async def check_points(self, interaction: discord.Interaction, 멤버: discord.Member = None):
        target = 멤버 or interaction.user
        pts = await db.get_points(interaction.guild.id, target.id)

        embed = discord.Embed(
            title=f"⭐ {target.display_name}의 활동 포인트",
            color=discord.Color.gold()
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="💎 보유 포인트", value=f"**{pts:,}** pt", inline=True)
        embed.set_footer(text="채팅 참여 및 출석으로 포인트를 쌓아보세요!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="포인트순위", description="서버 내 포인트 순위를 확인합니다")
    async def points_leaderboard(self, interaction: discord.Interaction):
        rows = await db.get_points_leaderboard(interaction.guild.id)
        if not rows:
            await interaction.response.send_message("❌ 아직 포인트 데이터가 없습니다.", ephemeral=True)
            return

        embed = discord.Embed(
            title="⭐ 활동 포인트 순위",
            color=discord.Color.gold()
        )
        medals = ["🥇", "🥈", "🥉"]
        for i, (user_id, pts) in enumerate(rows):
            member = interaction.guild.get_member(user_id)
            name = member.display_name if member else f"알 수 없음({user_id})"
            prefix = medals[i] if i < 3 else f"`{i+1}.`"
            embed.add_field(
                name=f"{prefix} {name}",
                value=f"**{pts:,}** pt",
                inline=False
            )
        embed.set_footer(text="채팅 참여, 출석 체크로 포인트를 획득하세요! | SSU Solved Bot")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="포인트지급", description="관리자가 특정 멤버에게 포인트를 지급합니다")
    @app_commands.describe(멤버="지급할 멤버", 포인트="지급할 포인트 수")
    @app_commands.default_permissions(administrator=True)
    async def give_points(self, interaction: discord.Interaction, 멤버: discord.Member, 포인트: int):
        if 포인트 <= 0:
            await interaction.response.send_message("❌ 포인트는 1 이상이어야 합니다.", ephemeral=True)
            return
        await db.add_points(interaction.guild.id, 멤버.id, 포인트)
        total = await db.get_points(interaction.guild.id, 멤버.id)
        await interaction.response.send_message(
            f"✅ {멤버.mention}에게 **{포인트:,}pt** 지급 완료! (현재 보유: {total:,}pt)"
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(Points(bot))
