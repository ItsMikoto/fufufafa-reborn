import discord
from discord.ext import commands
import random

from database import get_user_data, get_rupiah, update_rupiah
from utils import create_error_embed, create_success_embed, calculate_success_rate, format_rupiah

class PVPCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='rob')
    @commands.cooldown(1, 300, commands.BucketType.user)  # 5 minute cooldown
    async def rob_user(self, ctx, target: discord.Member):
        """Attempt to rob another user's rupiah!"""
        if target.id == ctx.author.id:
            embed = create_error_embed("❌ Invalid Target", "You can't rob yourself!")
            await ctx.send(embed=embed)
            return
        
        if target.bot:
            embed = create_error_embed("❌ Invalid Target", "You can't rob bots!")
            await ctx.send(embed=embed)
            return
        
        robber_data = await get_user_data(ctx.author.id)
        target_data = await get_user_data(target.id)
        
        robber_rupiah = robber_data[1]
        target_rupiah = target_data[1]
        target_vip = target_data[7]
        
        # Minimum rupiah requirement
        if robber_rupiah < 1000:
            embed = create_error_embed("❌ Insufficient Funds", "You need at least 1,000 Rp to attempt a robbery!")
            await ctx.send(embed=embed)
            return
        
        if target_rupiah < 500:
            embed = create_error_embed("❌ Poor Target", f"{target.display_name} doesn't have enough rupiah to rob!")
            await ctx.send(embed=embed)
            return
        
        # VIP Level 3+ immunity (Gold, Diamond, Royal)
        if target_vip >= 3:
            embed = discord.Embed(title="🛡️ VIP Protection!", color=0xffd700)
            embed.add_field(name="Immune Target", value=f"{target.display_name} has VIP Level {target_vip} protection!", inline=False)
            embed.add_field(name="Penalty", value="Failed robbery attempt: -200 Rp", inline=True)
            await update_rupiah(ctx.author.id, -200)
            await ctx.send(embed=embed)
            return
        
        # Success rate calculation (30-70% based on target's rupiah)
        success_rate = calculate_success_rate(target_rupiah, 70, 30)
        rob_success = random.random() * 100 < success_rate
        
        embed = discord.Embed(title="🥷 Robbery Attempt!", color=0x2f3136)
        embed.add_field(name="Robber", value=ctx.author.display_name, inline=True)
        embed.add_field(name="Target", value=target.display_name, inline=True)
        
        if rob_success:
            # Successful robbery
            max_steal = min(target_rupiah * 0.15, 2000)  # Max 15% or 2000 Rp
            stolen_amount = random.randint(int(max_steal * 0.5), int(max_steal))
            
            await update_rupiah(ctx.author.id, stolen_amount)
            await update_rupiah(target.id, -stolen_amount)
            
            embed.add_field(name="🎉 Success!", value=f"Stole {format_rupiah(stolen_amount)}!", inline=False)
            embed.color = 0x4ecdc4
            
            # Notify target via DM (if possible)
            try:
                target_dm = discord.Embed(title="🚨 You've Been Robbed!", color=0xff6b6b)
                target_dm.add_field(name="Robber", value=ctx.author.display_name, inline=True)
                target_dm.add_field(name="Stolen", value=format_rupiah(stolen_amount), inline=True)
                target_dm.add_field(name="Server", value=ctx.guild.name, inline=True)
                await target.send(embed=target_dm)
            except:
                pass  # Ignore if DMs are disabled
            
        else:
            # Failed robbery
            penalty = random.randint(200, 500)
            await update_rupiah(ctx.author.id, -penalty)
            
            embed.add_field(name="❌ Failed!", value=f"Caught! Penalty: -{format_rupiah(penalty)}", inline=False)
            embed.color = 0xff6b6b
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(PVPCommands(bot))