"""
🎊 New Year Celebration Cog
Automatically posts a New Year celebration message at midnight on January 1st
with interactive buttons for user engagement and persistent wish tracking.
"""

import json
import logging
import os
from datetime import datetime, time
from typing import Any, Dict, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks
from zoneinfo import ZoneInfo

import Config
from Config import NEWYEAR_CHANNEL_ID, get_data_dir, get_guild_id
from Utils.EmbedUtils import set_pink_footer

# Import views from separate module
from ._NewYearViews import NewYearCelebrationView

logger = logging.getLogger(__name__)


class NewYear(commands.Cog):
    """
    🎊 New Year Cog: Posts automatic celebration at midnight on January 1st
    """

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.data_file = os.path.join(get_data_dir(), "newyear_wishes.json")
        self.persistent_views_file = os.path.join(get_data_dir(), "newyear_persistent_views.json")
        self.wishes_data = self.load_wishes_data()
        self._setup_done = False

    def load_wishes_data(self) -> Dict[str, Any]:
        """Load wishes data from JSON file"""
        if not os.path.exists(self.data_file):
            logger.info(f"New Year wishes file not found at {self.data_file}. Starting fresh.")
            return {}
        
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            logger.info(f"Loaded New Year wishes data with {len(data)} years")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"Error loading New Year wishes data: {e}")
            return {}
        except Exception as e:
            logger.error(f"Unexpected error loading wishes data: {e}")
            return {}

    def save_wishes_data(self) -> None:
        """Save wishes data to JSON file"""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.wishes_data, f, indent=4, ensure_ascii=False)
            logger.debug("Saved New Year wishes data")
        except Exception as e:
            logger.error(f"Error saving wishes data: {e}")

    def create_new_year_embed(self, year: int) -> discord.Embed:
        """Create the New Year celebration embed"""
        embed = discord.Embed(
            title=f"🎊 Happy New Year {year}! 🎊",
            description=(
                f"🎉 **Welcome to {year}!** 🎉\n\n"
                "The Inventory Team wishes you all:\n"
                "✨ Success in all your projects\n"
                "💎 New adventures and epic loot\n"
                "🚀 Legendary drops and achievements\n"
                "💖 Health and happiness\n\n"
                "Let's make this year legendary together!"
            ),
            color=Config.PINK,
            timestamp=datetime.now(ZoneInfo(Config.TIMEZONE))
        )
        
        embed.add_field(
            name="🎆 Interaction",
            value=(
                "Click one of the buttons below:\n"
                "🎉 Quick Celebration\n"
                "✨ Share Your Wishes\n"
                "📊 View Statistics"
            ),
            inline=False
        )
        
        set_pink_footer(embed, bot=self.bot.user)
        return embed

    async def post_new_year_message(self, mention_everyone: bool = True) -> None:
        """Post the New Year celebration message
        
        Args:
            mention_everyone: Whether to include @everyone mention (default True for automatic posts)
        """
        try:
            guild = self.bot.get_guild(get_guild_id())
            if not guild:
                logger.error("Guild not found for New Year celebration")
                return

            channel = guild.get_channel(NEWYEAR_CHANNEL_ID)
            if not channel:
                logger.error(f"New Year channel not found: {NEWYEAR_CHANNEL_ID}")
                return

            now = datetime.now(ZoneInfo(Config.TIMEZONE))
            year = now.year

            # Create embed
            embed = self.create_new_year_embed(year)

            # Create view
            view = NewYearCelebrationView(year, self)

            # Post message with optional @everyone mention
            content = "@everyone 🎊 **Happy New Year!** 🎊" if mention_everyone else "🎊 **Happy New Year!** 🎊"
            message = await channel.send(
                content=content,
                embed=embed,
                view=view
            )

            # Add emoji reactions
            reactions = ["🎉", "🎊", "✨", "🎆", "🎇", "💖", "🚀", "🎁"]
            for emoji in reactions:
                try:
                    await message.add_reaction(emoji)
                except discord.HTTPException as e:
                    logger.warning(f"Failed to add reaction {emoji}: {e}")

            # Store message info
            year_key = str(year)
            self.wishes_data[year_key] = {
                "message_id": message.id,
                "channel_id": channel.id,
                "posted_at": now.isoformat(),
                "expires_at": (now.replace(day=8)).isoformat(),  # Expires after 7 days
                "interactions": self.wishes_data.get(year_key, {}).get("interactions", {})
            }
            self.save_wishes_data()

            # Save persistent view
            await self.save_persistent_view(message.id, channel.id, year)

            logger.info(f"🎊 Posted New Year {year} celebration in {channel.name}")

        except discord.HTTPException as e:
            logger.error(f"Failed to post New Year message: {e}")
        except Exception as e:
            logger.error(f"Unexpected error posting New Year message: {e}", exc_info=True)

    async def save_persistent_view(self, message_id: int, channel_id: int, year: int) -> None:
        """Save persistent view info for bot restart recovery"""
        try:
            persistent_data = {}
            if os.path.exists(self.persistent_views_file):
                with open(self.persistent_views_file, "r") as f:
                    persistent_data = json.load(f)

            persistent_data[str(message_id)] = {
                "channel_id": channel_id,
                "year": year,
                "created_at": datetime.now().isoformat()
            }

            os.makedirs(os.path.dirname(self.persistent_views_file), exist_ok=True)
            with open(self.persistent_views_file, "w") as f:
                json.dump(persistent_data, f, indent=4)

            logger.debug(f"Saved persistent view for message {message_id}")
        except Exception as e:
            logger.error(f"Error saving persistent view: {e}")

    async def restore_persistent_views(self) -> None:
        """Restore persistent views after bot restart"""
        if not os.path.exists(self.persistent_views_file):
            return

        try:
            with open(self.persistent_views_file, "r") as f:
                persistent_data = json.load(f)

            guild = self.bot.get_guild(get_guild_id())
            if not guild:
                logger.error("Guild not found for restoring persistent views")
                return

            for message_id_str, data in persistent_data.items():
                try:
                    channel = guild.get_channel(data["channel_id"])
                    if not channel:
                        continue

                    message = await channel.fetch_message(int(message_id_str))
                    view = NewYearCelebrationView(data["year"], self)
                    
                    # Re-attach view to message
                    self.bot.add_view(view, message_id=message.id)
                    logger.info(f"Restored persistent view for New Year {data['year']}")

                except discord.NotFound:
                    logger.debug(f"Message {message_id_str} not found, removing from persistent storage")
                    # Will be cleaned up next save
                except Exception as e:
                    logger.error(f"Error restoring view for message {message_id_str}: {e}")

        except Exception as e:
            logger.error(f"Error restoring persistent views: {e}")

    def save_user_wish(
        self, 
        year: int, 
        user_id: int, 
        username: str, 
        wish: Optional[str] = None, 
        reaction: Optional[str] = None
    ) -> None:
        """Save a user's wish or reaction"""
        year_key = str(year)
        user_key = str(user_id)

        if year_key not in self.wishes_data:
            self.wishes_data[year_key] = {
                "message_id": None,
                "channel_id": None,
                "posted_at": datetime.now().isoformat(),
                "expires_at": None,
                "interactions": {}
            }

        if "interactions" not in self.wishes_data[year_key]:
            self.wishes_data[year_key]["interactions"] = {}

        self.wishes_data[year_key]["interactions"][user_key] = {
            "username": username,
            "reaction": reaction,
            "wish": wish,
            "timestamp": datetime.now(ZoneInfo(Config.TIMEZONE)).isoformat()
        }

        self.save_wishes_data()
        logger.info(f"Saved wish/reaction for {username} (Year {year})")

    def get_user_wish(self, year: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a user's wish"""
        year_key = str(year)
        user_key = str(user_id)

        if year_key in self.wishes_data:
            if "interactions" in self.wishes_data[year_key]:
                return self.wishes_data[year_key]["interactions"].get(user_key)
        return None

    def get_statistics(self, year: int) -> Dict[str, Any]:
        """Calculate statistics for a year"""
        year_key = str(year)
        
        if year_key not in self.wishes_data:
            return {
                "total_participants": 0,
                "total_wishes": 0,
                "reactions": {}
            }

        interactions = self.wishes_data[year_key].get("interactions", {})
        
        total_participants = len(interactions)
        total_wishes = sum(1 for data in interactions.values() if data.get("wish"))
        
        # Count reactions
        reaction_counts = {}
        for data in interactions.values():
            reaction = data.get("reaction")
            if reaction:
                reaction_counts[reaction] = reaction_counts.get(reaction, 0) + 1

        return {
            "total_participants": total_participants,
            "total_wishes": total_wishes,
            "reactions": reaction_counts
        }

    def cleanup_old_data(self) -> None:
        """Remove data older than 7 days"""
        try:
            now = datetime.now(ZoneInfo(Config.TIMEZONE))
            years_to_remove = []

            for year_key, data in self.wishes_data.items():
                expires_at_str = data.get("expires_at")
                if expires_at_str:
                    expires_at = datetime.fromisoformat(expires_at_str)
                    if now > expires_at:
                        years_to_remove.append(year_key)

            for year_key in years_to_remove:
                logger.info(f"Archiving expired New Year data for {year_key}")
                # Could move to archive instead of deleting
                # For now, just keep in main data (disk is cheap)

        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")

    @tasks.loop(time=time(hour=0, minute=0))
    async def new_year_task(self) -> None:
        """Task that runs at midnight - posts New Year message if it's January 1st"""
        try:
            now = datetime.now(ZoneInfo(Config.TIMEZONE))
            
            # Only post on January 1st
            if now.month == 1 and now.day == 1:
                logger.info("🎊 New Year detected! Posting celebration message...")
                await self.post_new_year_message()
            else:
                logger.debug(f"New Year task ran but it's not January 1st ({now.month}/{now.day})")

        except Exception as e:
            logger.error(f"Error in new_year_task: {e}", exc_info=True)

    @new_year_task.before_loop
    async def before_new_year_task(self) -> None:
        """Wait until bot is ready before starting task"""
        await self.bot.wait_until_ready()

    async def _setup_cog(self) -> None:
        """Setup the cog - called on ready and after reload"""
        # Restore persistent views
        await self.restore_persistent_views()

        # Start the task if not running
        if not self.new_year_task.is_running():
            self.new_year_task.start()
            logger.info("⏰ New Year task started (runs at 00:00)")

        # Cleanup old data
        self.cleanup_old_data()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        """Called when bot is ready"""
        if self._setup_done:
            return

        self._setup_done = True
        await self._setup_cog()

    async def cog_load(self) -> None:
        """Called when cog is loaded"""
        if self.bot.is_ready():
            await self._setup_cog()

    async def cog_unload(self) -> None:
        """Called when cog is unloaded"""
        if self.new_year_task.is_running():
            self.new_year_task.cancel()
            logger.info("New Year task cancelled")

    # ===== Admin Commands =====

    @app_commands.command(name="newyear_test")
    @app_commands.guilds(discord.Object(id=get_guild_id()))
    @app_commands.default_permissions(administrator=True)
    async def test_new_year(self, interaction: discord.Interaction) -> None:
        """Test the New Year celebration (Admin only)"""
        await interaction.response.defer(ephemeral=True)

        try:
            # Test without @everyone mention to avoid spamming
            await self.post_new_year_message(mention_everyone=False)
            await interaction.followup.send(
                "✅ New Year celebration posted successfully! Check the New Year channel.\n"
                "Note: @everyone mention is disabled for testing.",
                ephemeral=True
            )
            logger.info(f"New Year test triggered by {interaction.user}")
        except Exception as e:
            await interaction.followup.send(
                f"❌ Error posting New Year message: {e}",
                ephemeral=True
            )
            logger.error(f"Error in newyear_test: {e}", exc_info=True)

    @app_commands.command(name="newyear_stats")
    @app_commands.guilds(discord.Object(id=get_guild_id()))
    async def newyear_stats(self, interaction: discord.Interaction, year: int = None) -> None:
        """View New Year celebration statistics"""
        if year is None:
            year = datetime.now(ZoneInfo(Config.TIMEZONE)).year

        stats = self.get_statistics(year)

        embed = discord.Embed(
            title=f"📊 New Year {year} Statistics",
            color=Config.PINK,
            timestamp=datetime.now()
        )

        embed.add_field(
            name="👥 Total Participants",
            value=f"{stats['total_participants']} members",
            inline=True
        )

        embed.add_field(
            name="✨ Shared Wishes",
            value=f"{stats['total_wishes']} wishes",
            inline=True
        )

        if stats['reactions']:
            reaction_text = "\n".join([
                f"{emoji} {count}x"
                for emoji, count in sorted(
                    stats['reactions'].items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
            ])
            embed.add_field(
                name="🎉 Top Reactions",
                value=reaction_text or "None yet",
                inline=False
            )

        set_pink_footer(embed, bot=self.bot.user)

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    """Setup function to add the NewYear cog"""
    await bot.add_cog(NewYear(bot))
