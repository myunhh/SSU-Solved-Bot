import discord
from discord.ext import commands
from discord import app_commands
from typing import Dict
import asyncio


class PollView(discord.ui.View):
    def __init__(self, question: str, options: list[str], poll_id: str):
        super().__init__(timeout=None)
        self.question = question
        self.options = options
        self.poll_id = poll_id
        self.votes: Dict[int, int] = {}  # user_id -> option_index
        self.closed = False

        for i, option in enumerate(options):
            btn = discord.ui.Button(
                label=option,
                style=discord.ButtonStyle.primary,
                custom_id=f"poll_{poll_id}_opt_{i}",
                emoji=self._num_emoji(i)
            )
            btn.callback = self._make_callback(i)
            self.add_item(btn)

        close_btn = discord.ui.Button(
            label="투표 종료",
            style=discord.ButtonStyle.danger,
            custom_id=f"poll_{poll_id}_close",
            emoji="🔒",
            row=1
        )
        close_btn.callback = self.close_poll
        self.add_item(close_btn)

    @staticmethod
    def _num_emoji(i: int) -> str:
        emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
        return emojis[i] if i < len(emojis) else "▪️"

    def _make_callback(self, option_index: int):
        async def callback(interaction: discord.Interaction):
            if self.closed:
                await interaction.response.send_message("❌ 이미 종료된 투표입니다.", ephemeral=True)
                return
            prev = self.votes.get(interaction.user.id)
            self.votes[interaction.user.id] = option_index
            if prev == option_index:
                await interaction.response.send_message(
                    f"이미 **{self.options[option_index]}**에 투표하셨습니다!", ephemeral=True
                )
            elif prev is not None:
                await interaction.response.send_message(
                    f"✅ 투표를 **{self.options[option_index]}**(으)로 변경했습니다!", ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    f"✅ **{self.options[option_index]}**에 투표했습니다!", ephemeral=True
                )
            await self._update_embed(interaction.message)
        return callback

    async def _update_embed(self, message: discord.Message):
        counts = [0] * len(self.options)
        for v in self.votes.values():
            counts[v] += 1
        total = sum(counts)

        embed = message.embeds[0] if message.embeds else discord.Embed(title=self.question)
        embed.clear_fields()
        for i, (opt, cnt) in enumerate(zip(self.options, counts)):
            pct = (cnt / total * 100) if total > 0 else 0
            bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
            embed.add_field(
                name=f"{self._num_emoji(i)} {opt}",
                value=f"{bar} **{cnt}표** ({pct:.1f}%)",
                inline=False
            )
        embed.set_footer(text=f"총 {total}표 참여")
        await message.edit(embed=embed, view=self)

    async def close_poll(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("❌ 관리 권한이 필요합니다.", ephemeral=True)
            return
        self.closed = True
        for item in self.children:
            item.disabled = True

        counts = [0] * len(self.options)
        for v in self.votes.values():
            counts[v] += 1
        total = sum(counts)
        winner_idx = counts.index(max(counts)) if total > 0 else None

        embed = interaction.message.embeds[0]
        embed.title = f"🔒 [종료] {self.question}"
        embed.color = discord.Color.red()
        embed.clear_fields()
        for i, (opt, cnt) in enumerate(zip(self.options, counts)):
            pct = (cnt / total * 100) if total > 0 else 0
            bar = "█" * int(pct / 10) + "░" * (10 - int(pct / 10))
            prefix = "🏆 " if i == winner_idx else ""
            embed.add_field(
                name=f"{prefix}{self._num_emoji(i)} {opt}",
                value=f"{bar} **{cnt}표** ({pct:.1f}%)",
                inline=False
            )
        embed.set_footer(text=f"최종 {total}표 | 투표 종료됨")

        await interaction.response.edit_message(embed=embed, view=self)


class Poll(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._poll_counter = 0

    @app_commands.command(name="투표", description="버튼형 투표를 생성합니다")
    @app_commands.describe(
        질문="투표 질문",
        선택지="선택지를 쉼표로 구분 (예: 찬성,반대,기권)"
    )
    async def create_poll(self, interaction: discord.Interaction, 질문: str, 선택지: str):
        options = [o.strip() for o in 선택지.split(",") if o.strip()]
        if len(options) < 2:
            await interaction.response.send_message("❌ 선택지를 2개 이상 입력해주세요. (쉼표로 구분)", ephemeral=True)
            return
        if len(options) > 9:
            await interaction.response.send_message("❌ 선택지는 최대 9개까지 가능합니다.", ephemeral=True)
            return

        self._poll_counter += 1
        poll_id = f"{interaction.guild.id}_{self._poll_counter}"

        embed = discord.Embed(
            title=f"📊 {질문}",
            description="아래 버튼을 눌러 투표하세요! 투표는 변경 가능합니다.",
            color=discord.Color.blurple()
        )
        for i, opt in enumerate(options):
            view_btn = PollView._num_emoji.__func__(None, i)  # noqa
            embed.add_field(
                name=f"{['1️⃣','2️⃣','3️⃣','4️⃣','5️⃣','6️⃣','7️⃣','8️⃣','9️⃣'][i]} {opt}",
                value="░░░░░░░░░░ **0표** (0.0%)",
                inline=False
            )
        embed.set_footer(text=f"총 0표 참여 | 생성: {interaction.user.display_name}")

        view = PollView(질문, options, poll_id)
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(Poll(bot))
