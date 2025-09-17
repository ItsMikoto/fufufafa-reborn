import discord
from discord.ext import commands
import datetime

from database import (
    get_user_data, get_rupiah, update_rupiah, update_daily_claim, 
    get_leaderboard, check_vip_upgrade
)
from utils import get_vip_info, create_error_embed, create_success_embed, format_rupiah, get_leaderboard_medals

class CurrencyCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='balance', aliases=['bal', 'money'])
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def balance(self, ctx):
        """Check your rupiah balance"""
        rupiah = await get_rupiah(ctx.author.id)
        user_data = await get_user_data(ctx.author.id)
        vip_level = user_data[7]
        vip_emoji, vip_name = get_vip_info(vip_level)
        
        embed = discord.Embed(title=f"💰 {ctx.author.display_name}'s Wallet", color=0x00ff00)
        embed.add_field(name="Rupiah Balance", value=f"💵 {format_rupiah(rupiah)}", inline=False)
        embed.add_field(name="VIP Status", value=f"{vip_emoji} {vip_name} (Level {vip_level})", inline=True)
        
        if user_data[8] > 0:  # loan_amount
            embed.add_field(name="💸 Active Loan", value=format_rupiah(user_data[8]), inline=True)
        
        await ctx.send(embed=embed)

    @commands.command(name='daily')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def daily_reward(self, ctx):
        """Claim your daily rupiah reward with streak bonuses!"""
        user_data = await get_user_data(ctx.author.id)
        last_claim = user_data[2]
        current_streak = user_data[3] or 0
        
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
        
        if last_claim == today:
            embed = create_error_embed("⏰ Already Claimed!", "You've already claimed your daily reward today!")
            await ctx.send(embed=embed)
            return
        
        # Calculate streak
        if last_claim == yesterday:
            # Continue streak
            new_streak = current_streak + 1
        elif last_claim is None or last_claim != yesterday:
            # Start new streak or reset
            new_streak = 1
        else:
            new_streak = 1
        
        # Calculate daily reward with streak multiplier
        base_reward = 500
        vip_level = user_data[7]
        vip_bonus = vip_level * 100
        
        # Streak bonus: +50% per day up to 300% (7 days)
        streak_multiplier = min(1 + (new_streak - 1) * 0.5, 3.0)
        streak_bonus = int((base_reward + vip_bonus) * (streak_multiplier - 1))
        total_reward = int((base_reward + vip_bonus) * streak_multiplier)
        
        await update_rupiah(ctx.author.id, total_reward)
        await update_daily_claim(ctx.author.id, today, new_streak)
        
        embed = discord.Embed(title="🎁 Daily Reward Claimed!", color=0x4ecdc4)
        embed.add_field(name="Base Reward", value=format_rupiah(base_reward), inline=True)
        
        if vip_bonus > 0:
            embed.add_field(name="VIP Bonus", value=f"✨ +{format_rupiah(vip_bonus)}", inline=True)
        
        if new_streak > 1:
            embed.add_field(name="🔥 Streak Bonus!", value=f"Day {new_streak} (+{format_rupiah(streak_bonus)})", inline=True)
            if new_streak >= 7:
                embed.add_field(name="🏆 Achievement!", value="7+ Day Streak Master!", inline=False)
        
        embed.add_field(name="Total Reward", value=f"💰 {format_rupiah(total_reward)}", inline=False)
        embed.set_footer(text=f"Current streak: {new_streak} days. Keep it up!")
        
        await ctx.send(embed=embed)

    @commands.command(name='leaderboard', aliases=['lb', 'top'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def leaderboard(self, ctx):
        """Show the top rupiah holders"""
        results = await get_leaderboard(10)
        
        if not results:
            embed = create_error_embed("❌ No Data", "No users found!")
            await ctx.send(embed=embed)
            return
        
        embed = discord.Embed(title="🏆 Rupiah Leaderboard", color=0xffd700)
        
        medals = get_leaderboard_medals()
        leaderboard_text = ""
        
        for i, (user_id, rupiah, vip_level) in enumerate(results):
            try:
                user = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
                username = user.display_name if user else f"User#{user_id}"
            except:
                username = f"Unknown User"
            
            vip_emoji, _ = get_vip_info(vip_level)
            
            leaderboard_text += f"{medals[i]} **{username}** {vip_emoji}\n💵 {format_rupiah(rupiah)}\n\n"
        
        embed.description = leaderboard_text
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(CurrencyCommands(bot))