"""
🎊 NewYear Views Module
Contains all Discord UI components (Views, Buttons, Modals) for the NewYear Cog.
Separated from main cog for better organization and maintainability.
"""

import logging
from datetime import datetime
from typing import TYPE_CHECKING

import discord

import Config
from Utils.EmbedUtils import set_pink_footer

if TYPE_CHECKING:
    from .NewYear import NewYear

logger = logging.getLogger(__name__)


# ===== MODALS =====


class WishModal(discord.ui.Modal, title="✨ Share Your New Year Wish"):
    """Modal for users to enter their New Year wishes"""

    wish_input = discord.ui.TextInput(
        label="Your New Year Wish",
        placeholder="I wish for...",
        style=discord.TextStyle.paragraph,
        required=True,
        max_length=500
    )

    def __init__(self, year: int, cog: "NewYear"):
        super().__init__()
        self.year = year
        self.cog = cog

    async def on_submit(self, interaction: discord.Interaction) -> None:
        """Handle modal submission"""
        wish_text = self.wish_input.value.strip()

        if not wish_text:
            await interaction.response.send_message(
                "❌ Please enter a wish!",
                ephemeral=True
            )
            return

        # Save the wish
        self.cog.save_user_wish(
            year=self.year,
            user_id=interaction.user.id,
            username=interaction.user.name,
            wish=wish_text,
            reaction="✨"  # Default reaction for wishes
        )

        # Send confirmation
        embed = discord.Embed(
            title="✨ Wish Saved!",
            description=f"Your New Year wish has been saved:\n\n*\"{wish_text}\"*",
            color=Config.PINK,
            timestamp=datetime.now()
        )
        set_pink_footer(embed, bot=interaction.client.user)

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

        logger.info(f"New Year wish saved for {interaction.user.name}")


# ===== MAIN VIEW =====


class NewYearCelebrationView(discord.ui.View):
    """Persistent view for New Year celebration with interactive buttons"""

    def __init__(self, year: int, cog: "NewYear"):
        super().__init__(timeout=None)  # Persistent view
        self.year = year
        self.cog = cog

    @discord.ui.button(
        label="🎉 Celebrate",
        style=discord.ButtonStyle.success,
        emoji="🎉",
        custom_id="newyear:celebrate",
        row=0
    )
    async def celebrate_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Quick celebration button"""
        # Save the celebration
        self.cog.save_user_wish(
            year=self.year,
            user_id=interaction.user.id,
            username=interaction.user.name,
            reaction="🎉"
        )

        # Send confirmation
        messages = [
            f"🎉 {interaction.user.mention} is celebrating the New Year!",
            f"🎊 {interaction.user.mention} wishes everyone a Happy New Year!",
            f"✨ {interaction.user.mention} joins the celebration!",
            f"🚀 {interaction.user.mention} is ready for an epic year!",
        ]

        import random
        message = random.choice(messages)

        embed = discord.Embed(
            title="🎉 Celebration Recorded!",
            description=message,
            color=Config.PINK,
            timestamp=datetime.now()
        )
        set_pink_footer(embed, bot=interaction.client.user)

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

        logger.info(f"{interaction.user.name} celebrated New Year {self.year}")

    @discord.ui.button(
        label="✨ Share Wish",
        style=discord.ButtonStyle.primary,
        emoji="✨",
        custom_id="newyear:wish",
        row=0
    )
    async def wish_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Open modal for sharing wishes"""
        modal = WishModal(self.year, self.cog)
        await interaction.response.send_modal(modal)

    @discord.ui.button(
        label="📊 Statistics",
        style=discord.ButtonStyle.secondary,
        emoji="📊",
        custom_id="newyear:stats",
        row=0
    )
    async def stats_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Show statistics"""
        stats = self.cog.get_statistics(self.year)

        embed = discord.Embed(
            title=f"📊 New Year {self.year} Statistics",
            description="Here's how our community celebrated!",
            color=Config.PINK,
            timestamp=datetime.now()
        )

        embed.add_field(
            name="👥 Total Participants",
            value=f"**{stats['total_participants']}** members joined",
            inline=True
        )

        embed.add_field(
            name="✨ Shared Wishes",
            value=f"**{stats['total_wishes']}** wishes",
            inline=True
        )

        embed.add_field(
            name="\u200b",  # Empty field for spacing
            value="\u200b",
            inline=True
        )

        if stats['reactions']:
            reaction_text = "\n".join([
                f"{emoji} **{count}** times"
                for emoji, count in sorted(
                    stats['reactions'].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            ])
            embed.add_field(
                name="🎉 Top Reactions",
                value=reaction_text,
                inline=False
            )

        # Check if user already participated
        user_wish = self.cog.get_user_wish(self.year, interaction.user.id)
        if user_wish:
            participation_text = "✅ You've participated!"
            if user_wish.get("wish"):
                participation_text += f"\n💭 Your wish: *\"{user_wish['wish'][:100]}...\"*"
            embed.add_field(
                name="Your Participation",
                value=participation_text,
                inline=False
            )

        set_pink_footer(embed, bot=interaction.client.user)

        await interaction.response.send_message(
            embed=embed,
            ephemeral=True
        )

        logger.info(f"{interaction.user.name} viewed New Year {self.year} statistics")
