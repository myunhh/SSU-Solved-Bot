import discord
from discord.ext import commands
from discord import app_commands
import database.db as db
import config


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _log(self, guild: discord.Guild, embed: discord.Embed):
        settings = await db.get_guild_settings(guild.id)
        log_ch_id = config.LOG_CHANNEL_ID
        if settings and settings[3]:
            log_ch_id = settings[3]
        ch = guild.get_channel(log_ch_id)
        if ch:
            await ch.send(embed=embed)

    @app_commands.command(name="경고", description="멤버에게 경고를 부여합니다")
    @app_commands.describe(멤버="경고를 줄 멤버", 이유="경고 이유")
    @app_commands.default_permissions(kick_members=True)
    async def warn(self, interaction: discord.Interaction, 멤버: discord.Member, 이유: str):
        if 멤버.bot:
            await interaction.response.send_message("❌ 봇에게 경고를 줄 수 없습니다.", ephemeral=True)
            return
        if 멤버 == interaction.user:
            await interaction.response.send_message("❌ 자신에게 경고를 줄 수 없습니다.", ephemeral=True)
            return

        await db.add_warning(interaction.guild.id, 멤버.id, interaction.user.id, 이유)
        count = await db.count_warnings(interaction.guild.id, 멤버.id)

        embed = discord.Embed(
            title=f"⚠️ 경고 부여",
            color=discord.Color.yellow()
        )
        embed.add_field(name="대상", value=멤버.mention, inline=True)
        embed.add_field(name="이유", value=이유, inline=True)
        embed.add_field(name="누적 경고", value=f"{count}/{config.MAX_WARNINGS}회", inline=True)
        embed.set_footer(text=f"경고 부여: {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)
        await self._log(interaction.guild, embed)

        # DM 알림
        try:
            dm_embed = discord.Embed(
                title=f"⚠️ {interaction.guild.name}에서 경고를 받았습니다",
                description=f"**이유**: {이유}\n**누적 경고**: {count}/{config.MAX_WARNINGS}회",
                color=discord.Color.yellow()
            )
            await 멤버.send(embed=dm_embed)
        except Exception:
            pass

        # 최대 경고 초과 시 자동 kick
        if count >= config.MAX_WARNINGS:
            try:
                kick_embed = discord.Embed(
                    title="🚨 자동 강제퇴장",
                    description=f"{멤버.mention}이 경고 {config.MAX_WARNINGS}회를 초과하여 자동 퇴장되었습니다.",
                    color=discord.Color.red()
                )
                await 멤버.kick(reason=f"경고 {config.MAX_WARNINGS}회 초과")
                await interaction.channel.send(embed=kick_embed)
                await self._log(interaction.guild, kick_embed)
                await db.clear_warnings(interaction.guild.id, 멤버.id)
            except discord.Forbidden:
                await interaction.channel.send("❌ 해당 멤버를 퇴장시킬 권한이 없습니다.")

    @app_commands.command(name="경고목록", description="멤버의 경고 내역을 조회합니다")
    @app_commands.describe(멤버="조회할 멤버")
    @app_commands.default_permissions(kick_members=True)
    async def warn_list(self, interaction: discord.Interaction, 멤버: discord.Member):
        warnings = await db.get_warnings(interaction.guild.id, 멤버.id)
        if not warnings:
            await interaction.response.send_message(f"✅ {멤버.display_name}님의 경고 기록이 없습니다.", ephemeral=True)
            return

        embed = discord.Embed(
            title=f"⚠️ {멤버.display_name}의 경고 목록 ({len(warnings)}/{config.MAX_WARNINGS})",
            color=discord.Color.yellow()
        )
        for i, (warn_id, mod_id, reason, created_at) in enumerate(warnings, 1):
            mod = interaction.guild.get_member(mod_id)
            mod_name = mod.display_name if mod else f"ID:{mod_id}"
            embed.add_field(
                name=f"#{i} — {created_at[:10]}",
                value=f"**이유**: {reason}\n**담당자**: {mod_name}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="경고초기화", description="멤버의 경고를 모두 초기화합니다 (관리자 전용)")
    @app_commands.describe(멤버="초기화할 멤버")
    @app_commands.default_permissions(administrator=True)
    async def clear_warns(self, interaction: discord.Interaction, 멤버: discord.Member):
        await db.clear_warnings(interaction.guild.id, 멤버.id)
        await interaction.response.send_message(f"✅ {멤버.mention}의 경고가 모두 초기화되었습니다.", ephemeral=True)

    @app_commands.command(name="kick", description="멤버를 서버에서 퇴장시킵니다")
    @app_commands.describe(멤버="퇴장시킬 멤버", 이유="퇴장 이유")
    @app_commands.default_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, 멤버: discord.Member, 이유: str = "이유 없음"):
        if 멤버.top_role >= interaction.user.top_role:
            await interaction.response.send_message("❌ 자신보다 높거나 같은 역할의 멤버를 퇴장시킬 수 없습니다.", ephemeral=True)
            return
        await 멤버.kick(reason=이유)
        embed = discord.Embed(
            title="👢 멤버 퇴장",
            description=f"{멤버.mention}을 퇴장시켰습니다.\n**이유**: {이유}",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
        await self._log(interaction.guild, embed)

    @app_commands.command(name="ban", description="멤버를 서버에서 영구 차단합니다")
    @app_commands.describe(멤버="차단할 멤버", 이유="차단 이유")
    @app_commands.default_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, 멤버: discord.Member, 이유: str = "이유 없음"):
        if 멤버.top_role >= interaction.user.top_role:
            await interaction.response.send_message("❌ 자신보다 높거나 같은 역할의 멤버를 차단할 수 없습니다.", ephemeral=True)
            return
        await 멤버.ban(reason=이유, delete_message_days=0)
        embed = discord.Embed(
            title="🔨 멤버 차단",
            description=f"{멤버.mention}을 차단했습니다.\n**이유**: {이유}",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
        await self._log(interaction.guild, embed)

    @app_commands.command(name="청소", description="채널의 메시지를 대량 삭제합니다")
    @app_commands.describe(개수="삭제할 메시지 수 (최대 100)")
    @app_commands.default_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction, 개수: app_commands.Range[int, 1, 100] = 10):
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=개수)
        await interaction.followup.send(f"🗑️ **{len(deleted)}개** 메시지를 삭제했습니다.", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
