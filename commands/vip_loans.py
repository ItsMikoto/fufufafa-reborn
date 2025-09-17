import discord
from discord.ext import commands
import datetime
import asyncio
from typing import Optional

from database import (
    get_user_data, get_rupiah, update_rupiah, update_loan, 
    add_loan_record, clear_loan
)
from utils import (
    get_vip_info, get_vip_thresholds, get_vip_loan_limits, 
    get_vip_interest_rates, create_error_embed, create_success_embed, 
    create_info_embed, format_rupiah
)

class VIPLoansCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='vip')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def vip_status(self, ctx):
        """Check your VIP status and benefits"""
        user_data = await get_user_data(ctx.author.id)
        vip_level = user_data[7]
        total_winnings = user_data[4]
        
        vip_emoji, vip_name = get_vip_info(vip_level)
        vip_thresholds = get_vip_thresholds()
        
        embed = discord.Embed(title=f"👑 VIP Status: {vip_name}", color=0xffd700)
        embed.add_field(name="Current Level", value=f"{vip_emoji} Level {vip_level}", inline=True)
        embed.add_field(name="Total Winnings", value=format_rupiah(total_winnings), inline=True)
        
        # Show progress to next level
        if vip_level < 5:
            next_threshold = vip_thresholds[vip_level + 1]
            progress = total_winnings / next_threshold * 100
            remaining = next_threshold - total_winnings
            
            embed.add_field(name=f"Progress to Level {vip_level + 1}", 
                          value=f"{progress:.1f}% ({format_rupiah(remaining)} remaining)", 
                          inline=False)
        else:
            embed.add_field(name="Status", value="🌟 Maximum VIP Level Achieved!", inline=False)
        
        # VIP Benefits
        daily_bonus = vip_level * 100
        loan_limits = get_vip_loan_limits()
        interest_rates = get_vip_interest_rates()
        
        benefits = f"• Daily bonus: +{format_rupiah(daily_bonus)}\n"
        if vip_level > 0:
            benefits += f"• Max loan: {format_rupiah(loan_limits[vip_level])}\n"
            benefits += f"• Loan interest: {interest_rates[vip_level]*100}%\n"
        if vip_level >= 3:
            benefits += f"• Robbery immunity 🛡️\n"
        
        embed.add_field(name="Benefits", value=benefits, inline=False)
        await ctx.send(embed=embed)

    @commands.command(name='loan')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def request_loan(self, ctx, amount: int):
        """Request a loan (VIP level 1+ required)"""
        if amount <= 0:
            embed = create_error_embed("❌ Invalid Amount", "Loan amount must be positive!")
            await ctx.send(embed=embed)
            return
        
        user_data = await get_user_data(ctx.author.id)
        vip_level = user_data[7]
        current_loan = user_data[8]
        
        if vip_level < 1:
            embed = create_error_embed("❌ VIP Required", "You need VIP Bronze level or higher to request loans!")
            await ctx.send(embed=embed)
            return
        
        if current_loan > 0:
            embed = create_error_embed("❌ Active Loan", f"You already have an active loan of {format_rupiah(current_loan)}!")
            await ctx.send(embed=embed)
            return
        
        # Loan limits based on VIP level
        loan_limits = get_vip_loan_limits()
        max_loan = loan_limits[min(vip_level, 5)]
        
        if amount > max_loan:
            embed = create_error_embed("❌ Limit Exceeded", f"Maximum loan for your VIP level: {format_rupiah(max_loan)}")
            await ctx.send(embed=embed)
            return
        
        # Interest rate based on VIP level (lower VIP = higher interest)
        interest_rates = get_vip_interest_rates()
        interest_rate = interest_rates[min(vip_level, 5)]
        
        # Loan duration: 7 days
        due_date = (datetime.datetime.now() + datetime.timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
        total_repayment = int(amount * (1 + interest_rate))
        
        embed = discord.Embed(title="💰 Loan Application", color=0xffd93d)
        embed.add_field(name="Loan Amount", value=format_rupiah(amount), inline=True)
        embed.add_field(name="Interest Rate", value=f"{interest_rate*100}%", inline=True)
        embed.add_field(name="Total Repayment", value=format_rupiah(total_repayment), inline=True)
        embed.add_field(name="Due Date", value=due_date, inline=False)
        embed.set_footer(text="React with ✅ to confirm or ❌ to cancel")
        
        message = await ctx.send(embed=embed)
        await message.add_reaction("✅")
        await message.add_reaction("❌")
        
        def check(reaction, user):
            return user == ctx.author and str(reaction.emoji) in ["✅", "❌"] and reaction.message.id == message.id
        
        try:
            reaction, user = await self.bot.wait_for('reaction_add', timeout=30.0, check=check)
            if str(reaction.emoji) == "✅":
                # Approve loan
                await update_rupiah(ctx.author.id, amount)
                await update_loan(ctx.author.id, total_repayment, due_date)
                await add_loan_record(ctx.author.id, amount, interest_rate, due_date)
                
                embed = discord.Embed(title="✅ Loan Approved!", color=0x4ecdc4)
                embed.add_field(name="Received", value=format_rupiah(amount), inline=True)
                embed.add_field(name="Must Repay", value=format_rupiah(total_repayment), inline=True)
                embed.set_footer(text=f"Due: {due_date}")
                
            else:
                embed = discord.Embed(title="❌ Loan Cancelled", color=0xff6b6b)
                
        except asyncio.TimeoutError:
            embed = discord.Embed(title="⏰ Loan Application Expired", color=0xff6b6b)
        
        await message.edit(embed=embed)
        await message.clear_reactions()

    @commands.command(name='repay')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def repay_loan(self, ctx, amount: Optional[int] = None):
        """Repay your loan (full amount if no amount specified)"""
        user_data = await get_user_data(ctx.author.id)
        loan_amount = user_data[8] or 0
        
        if loan_amount <= 0:
            embed = create_error_embed("❌ No Active Loan", "You don't have any active loans!")
            await ctx.send(embed=embed)
            return
        
        # Ensure amount is not None for type safety
        repay_amount: int
        if amount is None:
            repay_amount = loan_amount
        else:
            repay_amount = amount
        
        if repay_amount <= 0:
            embed = create_error_embed("❌ Invalid Amount", "Repayment amount must be positive!")
            await ctx.send(embed=embed)
            return
        
        if repay_amount > loan_amount:
            repay_amount = loan_amount
        
        user_rupiah = await get_rupiah(ctx.author.id)
        if repay_amount > user_rupiah:
            embed = create_error_embed("❌ Insufficient Funds", f"You don't have enough rupiah! Balance: {format_rupiah(user_rupiah)}")
            await ctx.send(embed=embed)
            return
        
        # Process repayment
        await update_rupiah(ctx.author.id, -repay_amount)
        new_loan_amount = loan_amount - repay_amount
        
        if new_loan_amount <= 0:
            await clear_loan(ctx.author.id)
            embed = discord.Embed(title="✅ Loan Fully Repaid!", color=0x4ecdc4)
            embed.add_field(name="Paid", value=format_rupiah(repay_amount), inline=True)
            embed.add_field(name="Status", value="Loan Cleared! 🎉", inline=True)
        else:
            await update_loan(ctx.author.id, new_loan_amount, user_data[9])  # Keep same due date
            embed = discord.Embed(title="💰 Partial Repayment", color=0xffd93d)
            embed.add_field(name="Paid", value=format_rupiah(repay_amount), inline=True)
            embed.add_field(name="Remaining", value=format_rupiah(new_loan_amount), inline=True)
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(VIPLoansCommands(bot))