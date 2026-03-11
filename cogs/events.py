import discord
from discord.ext import commands, tasks
from discord import app_commands
from datetime import datetime
import database.db as db
import config


class Events(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.reminder_loop.start()

    def cog_unload(self):
        self.reminder_loop.cancel()

    @tasks.loop(hours=1)
    async def reminder_loop(self):
        """매 시간 체크 - 내일 일정에 D-1 알림 전송"""
        for guild in self.bot.guilds:
            events = await db.get_upcoming_events(guild.id)
            if not events:
                continue

            settings = await db.get_guild_settings(guild.id)
            announce_ch_id = config.ANNOUNCEMENT_CHANNEL_ID
            if settings and settings[4]:
                announce_ch_id = settings[4]
            channel = guild.get_channel(announce_ch_id)
            if channel is None:
                continue

            for event in events:
                event_id, title, description, event_date = event
                embed = discord.Embed(
                    title=f"⏰ [D-1] 내일 일정 알림: {title}",
                    description=description or "설명 없음",
                    color=discord.Color.orange()
                )
                embed.add_field(name="📅 날짜", value=event_date, inline=True)
                embed.set_footer(text="SSU Solved Bot • 일정 알림")
                await channel.send("@here", embed=embed)
                await db.mark_event_reminded(event_id)

    @reminder_loop.before_loop
    async def before_reminder(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="일정등록", description="새 일정을 등록합니다")
    @app_commands.describe(
        제목="일정 제목",
        날짜="일정 날짜 (YYYY-MM-DD 형식)",
        설명="일정 설명 (선택사항)"
    )
    @app_commands.default_permissions(manage_events=True)
    async def add_event(
        self,
        interaction: discord.Interaction,
        제목: str,
        날짜: str,
        설명: str = ""
    ):
        try:
            datetime.strptime(날짜, "%Y-%m-%d")
        except ValueError:
            await interaction.response.send_message(
                "❌ 날짜 형식이 올바르지 않습니다. `YYYY-MM-DD` 형식으로 입력해주세요.", ephemeral=True
            )
            return

        event_id = await db.add_event(interaction.guild.id, 제목, 설명, 날짜)
        embed = discord.Embed(
            title=f"✅ 일정 등록 완료 (ID: {event_id})",
            color=discord.Color.green()
        )
        embed.add_field(name="📌 제목", value=제목, inline=False)
        embed.add_field(name="📅 날짜", value=날짜, inline=True)
        if 설명:
            embed.add_field(name="📝 설명", value=설명, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="일정목록", description="예정된 일정 목록을 확인합니다")
    async def list_events(self, interaction: discord.Interaction):
        events = await db.get_events(interaction.guild.id)
        if not events:
            await interaction.response.send_message("📅 예정된 일정이 없습니다.", ephemeral=True)
            return

        embed = discord.Embed(
            title="📅 일정 목록",
            color=discord.Color.blurple()
        )
        today = datetime.today().strftime("%Y-%m-%d")
        for event in events:
            event_id, title, description, event_date = event
            days_left = (datetime.strptime(event_date, "%Y-%m-%d") - datetime.today()).days
            if days_left == 0:
                d_label = "**[D-Day] 🔥**"
            elif days_left > 0:
                d_label = f"**[D-{days_left}]**"
            else:
                d_label = f"**[D+{abs(days_left)}]**"

            embed.add_field(
                name=f"{d_label} {title} (ID: {event_id})",
                value=f"📅 {event_date}" + (f"\n{description}" if description else ""),
                inline=False
            )
        embed.set_footer(text=f"오늘: {today}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="일정삭제", description="일정을 삭제합니다 (관리자 전용)")
    @app_commands.describe(event_id="삭제할 일정의 ID (일정목록에서 확인)")
    @app_commands.default_permissions(manage_events=True)
    async def delete_event(self, interaction: discord.Interaction, event_id: int):
        await db.delete_event(event_id, interaction.guild.id)
        await interaction.response.send_message(f"✅ ID **{event_id}** 일정이 삭제되었습니다.", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Events(bot))
