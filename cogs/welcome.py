import discord
from discord.ext import commands
from discord import app_commands
import config
import database.db as db


TIER_NAMES = {
    0: "Unrated", 1: "B5", 2: "B4", 3: "B3", 4: "B2", 5: "B1",
    6: "S5", 7: "S4", 8: "S3", 9: "S2", 10: "S1",
    11: "G5", 12: "G4", 13: "G3", 14: "G2", 15: "G1",
    16: "P5", 17: "P4", 18: "P3", 19: "P2", 20: "P1",
    21: "D5", 22: "D4", 23: "D3", 24: "D2", 25: "D1",
    26: "R5", 27: "R4", 28: "R3", 29: "R2", 30: "R1",
}

TIER_COLORS = {
    0: 0x818386,   # Unrated
    1: 0xad5600,   # Bronze
    6: 0x435f7a,   # Silver
    11: 0xec9a00,  # Gold
    16: 0x27e2a4,  # Platinum
    21: 0x00b4fc,  # Diamond
    26: 0xff0062,  # Ruby
}


def get_tier_color(tier: int) -> int:
    bracket = (tier // 5) * 5
    return TIER_COLORS.get(bracket, 0x818386)


class WelcomeRoleButton(discord.ui.Button):
    def __init__(self):
        super().__init__(
            label="✅ 멤버 역할 받기",
            style=discord.ButtonStyle.success,
            custom_id="welcome_role_btn"  # 고정 custom_id (role_id 미포함)
        )

    async def callback(self, interaction: discord.Interaction):
        # 버튼 자체 콜백은 사용하지 않고 on_interaction 리스너에서 전역 처리합니다.
        # 이렇게 해야 봇 재시작 후 기존 메시지에서도 완벽하게 동작합니다.
        pass


class WelcomeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(WelcomeRoleButton())


class Welcome(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        settings = await db.get_guild_settings(member.guild.id)

        # 환경변수 또는 DB 설정에서 채널/역할 가져오기
        welcome_channel_id = config.WELCOME_CHANNEL_ID
        welcome_role_id = config.WELCOME_ROLE_ID

        if settings:
            if settings[1]:  # welcome_channel_id
                welcome_channel_id = settings[1]
            if settings[2]:  # welcome_role_id
                welcome_role_id = settings[2]

        channel = member.guild.get_channel(welcome_channel_id)
        if channel is None:
            return

        embed = discord.Embed(
            title=f"🎉 {member.display_name}님, SSU Solved에 오신 걸 환영합니다!",
            description=(
                f"안녕하세요, {member.mention}님! 👋\n\n"
                "**SSU Solved Bot**은 우리 소모임을 위한 관리 봇입니다.\n\n"
                "📌 **시작하기**\n"
                "아래 버튼을 눌러 **멤버 역할**을 받고 활동을 시작해보세요!\n\n"
            ),
            color=discord.Color.blurple(),
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"SSU Solved Bot • {member.guild.name}")

        view = WelcomeView() if welcome_role_id else None
        await channel.send(embed=embed, view=view)

        # 로그 채널
        log_channel_id = config.LOG_CHANNEL_ID
        if settings and settings[3]:
            log_channel_id = settings[3]
        log_ch = member.guild.get_channel(log_channel_id)
        if log_ch:
            log_embed = discord.Embed(
                description=f"📥 {member.mention} (`{member.name}`) 님이 서버에 참가했습니다.",
                color=discord.Color.green()
            )
            await log_ch.send(embed=log_embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        settings = await db.get_guild_settings(member.guild.id)
        log_channel_id = config.LOG_CHANNEL_ID
        if settings and settings[3]:
            log_channel_id = settings[3]
        log_ch = member.guild.get_channel(log_channel_id)
        if log_ch:
            log_embed = discord.Embed(
                description=f"📤 {member.mention} (`{member.name}`) 님이 서버를 떠났습니다.",
                color=discord.Color.red()
            )
            await log_ch.send(embed=log_embed)

    @app_commands.command(name="환영설정", description="환영 채널과 역할을 설정합니다 (관리자 전용)")
    @app_commands.describe(
        channel="환영 메시지를 보낼 채널",
        role="신규 멤버에게 부여할 역할"
    )
    @app_commands.default_permissions(administrator=True)
    async def set_welcome(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        role: discord.Role
    ):
        await db.upsert_guild_setting(
            interaction.guild.id,
            welcome_channel_id=channel.id,
            welcome_role_id=role.id
        )
        embed = discord.Embed(
            title="✅ 환영 설정 완료",
            description=f"**채널**: {channel.mention}\n**역할**: {role.mention}",
            color=discord.Color.green()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        """환영 버튼 클릭 처리 - DB에서 role_id를 동적으로 읽어 역할 부여"""
        if interaction.type != discord.InteractionType.component:
            return
        if interaction.data.get("custom_id") != "welcome_role_btn":
            return

        # DB 또는 config에서 role_id 조회
        settings = await db.get_guild_settings(interaction.guild.id)
        role_id = config.WELCOME_ROLE_ID
        if settings and settings[2]:
            role_id = settings[2]

        if not role_id:
            await interaction.response.send_message("❌ 역할이 설정되지 않았습니다. 관리자에게 문의하세요.", ephemeral=True)
            return

        role = interaction.guild.get_role(role_id)
        if role is None:
            await interaction.response.send_message("❌ 역할을 찾을 수 없습니다. 관리자에게 문의하세요.", ephemeral=True)
            return
        if any(r.id == role_id for r in interaction.user.roles):
            await interaction.response.send_message("이미 **솔브드 부원** 역할을 가지고 있습니다!", ephemeral=True)
            return

        await interaction.user.add_roles(role, reason="환영 버튼으로 역할 부여")
        await interaction.response.send_message(
            f"🎉 **{role.name}** 역할이 부여되었습니다! SSU Solved 활동에 오신 걸 환영해요!", ephemeral=True
        )
        try:
            await interaction.message.delete()
        except discord.Forbidden:
            pass


async def setup(bot: commands.Bot):
    await bot.add_cog(Welcome(bot))
