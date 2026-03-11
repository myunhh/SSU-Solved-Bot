import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import uuid
import database.db as db
import config


class AttendanceButton(discord.ui.Button):
    def __init__(self, session_id: str):
        super().__init__(
            label="✅ 출석하기",
            style=discord.ButtonStyle.success,
            custom_id=f"attend_{session_id}",
            emoji="📋"
        )
        self.session_id = session_id

    async def callback(self, interaction: discord.Interaction):
        newly_checked = await db.mark_attendance(
            self.session_id, interaction.guild.id, interaction.user.id
        )
        await db.add_points(interaction.guild.id, interaction.user.id, config.POINTS_ATTENDANCE_BONUS)

        if newly_checked:
            await interaction.response.send_message(
                f"✅ {interaction.user.mention} 출석 완료! (+{config.POINTS_ATTENDANCE_BONUS}포인트)", ephemeral=True
            )
        else:
            await interaction.response.send_message("이미 출석하셨습니다!", ephemeral=True)

        # 출석 인원 수 업데이트
        attendees = await db.get_attendance_list(self.session_id)
        embed = interaction.message.embeds[0]
        embed.set_field_at(0, name="✅ 출석 인원", value=f"{len(attendees)}명", inline=True)
        await interaction.message.edit(embed=embed)


class AttendanceView(discord.ui.View):
    def __init__(self, session_id: str):
        super().__init__(timeout=None)
        self.session_id = session_id
        self.add_item(AttendanceButton(session_id))


class Attendance(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="출석시작", description="출석 체크 세션을 시작합니다")
    @app_commands.describe(분="출석 시간 (분, 기본 5분)")
    @app_commands.default_permissions(manage_messages=True)
    async def start_attendance(self, interaction: discord.Interaction, 분: int = 5):
        session_id = str(uuid.uuid4())[:8]
        await db.create_attendance_session(session_id, interaction.guild.id, interaction.channel.id)

        embed = discord.Embed(
            title="📋 출석 체크",
            description=f"**{분}분** 안에 아래 버튼을 눌러 출석해주세요!",
            color=discord.Color.green()
        )
        embed.add_field(name="✅ 출석 인원", value="0명", inline=True)
        embed.add_field(name="⏱️ 종료 시간", value=f"{분}분 후", inline=True)
        embed.set_footer(text=f"세션 ID: {session_id} | SSU Solved Bot")

        view = AttendanceView(session_id)
        await interaction.response.send_message(embed=embed, view=view)
        msg = await interaction.original_response()
        await db.update_session_message(session_id, msg.id)

        # 시간 종료 후 자동 마감
        await asyncio.sleep(분 * 60)
        await db.close_session(session_id)

        attendees = await db.get_attendance_list(session_id)
        closed_embed = discord.Embed(
            title="🔒 출석 체크 종료",
            description=f"출석 세션이 종료되었습니다.",
            color=discord.Color.red()
        )
        closed_embed.add_field(name="✅ 최종 출석 인원", value=f"{len(attendees)}명", inline=True)

        names = []
        for uid, checked_at in attendees:
            member = interaction.guild.get_member(uid)
            names.append(member.display_name if member else f"ID:{uid}")
        if names:
            closed_embed.add_field(name="📋 출석자 목록", value=", ".join(names), inline=False)

        for item in view.children:
            item.disabled = True
        try:
            await msg.edit(embed=closed_embed, view=view)
        except Exception:
            pass

    @app_commands.command(name="출석통계", description="멤버의 출석 통계를 확인합니다")
    @app_commands.describe(멤버="조회할 멤버 (미입력 시 본인)")
    async def attendance_stats(self, interaction: discord.Interaction, 멤버: discord.Member = None):
        target = 멤버 or interaction.user
        count = await db.get_user_attendance_count(interaction.guild.id, target.id)
        total = await db.get_total_sessions(interaction.guild.id)

        embed = discord.Embed(
            title=f"📊 {target.display_name}의 출석 통계",
            color=discord.Color.blurple()
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name="✅ 출석 횟수", value=f"{count}회", inline=True)
        embed.add_field(name="📋 전체 세션", value=f"{total}회", inline=True)
        if total > 0:
            rate = count / total * 100
            bar_len = int(rate / 10)
            bar = "█" * bar_len + "░" * (10 - bar_len)
            embed.add_field(name="📈 출석률", value=f"{bar} **{rate:.1f}%**", inline=False)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Attendance(bot))
