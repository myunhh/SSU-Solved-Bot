import discord
from discord.ext import commands
from discord import app_commands
import config
import database.db as db


class Announcement(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="공지", description="공지 채널에 임베드 공지를 전송합니다 (관리자 전용)")
    @app_commands.describe(
        제목="공지 제목",
        내용="공지 내용",
        이미지="이미지 URL (선택사항)"
    )
    @app_commands.default_permissions(administrator=True)
    async def announce(
        self,
        interaction: discord.Interaction,
        제목: str,
        내용: str,
        이미지: str = None
    ):
        settings = await db.get_guild_settings(interaction.guild.id)
        announce_ch_id = config.ANNOUNCEMENT_CHANNEL_ID
        if settings and settings[4]:
            announce_ch_id = settings[4]

        channel = interaction.guild.get_channel(announce_ch_id)
        if channel is None:
            await interaction.response.send_message(
                "❌ 공지 채널이 설정되어 있지 않습니다. `/채널설정` 명령어를 먼저 사용해주세요.",
                ephemeral=True
            )
            return

        embed = discord.Embed(
            title=f"📢 {제목}",
            description=내용,
            color=discord.Color.blurple()
        )
        embed.set_footer(
            text=f"공지 by {interaction.user.display_name}",
            icon_url=interaction.user.display_avatar.url
        )
        if 이미지:
            embed.set_image(url=이미지)

        await channel.send("@everyone", embed=embed)
        await interaction.response.send_message(f"✅ {channel.mention}에 공지를 전송했습니다.", ephemeral=True)

    @app_commands.command(name="dm공지", description="서버 전체 멤버에게 DM을 발송합니다 (관리자 전용)")
    @app_commands.describe(내용="DM으로 보낼 내용")
    @app_commands.default_permissions(administrator=True)
    async def dm_announce(self, interaction: discord.Interaction, 내용: str):
        await interaction.response.defer(ephemeral=True)

        embed = discord.Embed(
            title=f"📬 {interaction.guild.name} - 공지",
            description=내용,
            color=discord.Color.blurple()
        )
        embed.set_footer(text="SSU Solved Bot")

        success_count = 0
        fail_count = 0
        for member in interaction.guild.members:
            if member.bot:
                continue
            try:
                await member.send(embed=embed)
                success_count += 1
            except Exception:
                fail_count += 1

        await interaction.followup.send(
            f"✅ DM 발송 완료!\n성공: **{success_count}명** | 실패(DM 비활성화 등): **{fail_count}명**",
            ephemeral=True
        )

    @app_commands.command(name="채널설정", description="봇 채널 설정 (공지/로그/출석)")
    @app_commands.describe(
        공지채널="공지를 보낼 채널",
        로그채널="봇 로그 채널",
        출석채널="출석 채널"
    )
    @app_commands.default_permissions(administrator=True)
    async def channel_settings(
        self,
        interaction: discord.Interaction,
        공지채널: discord.TextChannel = None,
        로그채널: discord.TextChannel = None,
        출석채널: discord.TextChannel = None,
    ):
        kwargs = {}
        desc_lines = []
        if 공지채널:
            kwargs["announce_channel_id"] = 공지채널.id
            desc_lines.append(f"📢 공지 채널: {공지채널.mention}")
        if 로그채널:
            kwargs["log_channel_id"] = 로그채널.id
            desc_lines.append(f"📋 로그 채널: {로그채널.mention}")
        if 출석채널:
            kwargs["attend_channel_id"] = 출석채널.id
            desc_lines.append(f"✅ 출석 채널: {출석채널.mention}")

        if not kwargs:
            await interaction.response.send_message("❌ 설정할 채널을 하나 이상 선택하세요.", ephemeral=True)
            return

        await db.upsert_guild_setting(interaction.guild.id, **kwargs)
        embed = discord.Embed(title="✅ 채널 설정 완료", description="\n".join(desc_lines), color=discord.Color.green())
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Announcement(bot))
