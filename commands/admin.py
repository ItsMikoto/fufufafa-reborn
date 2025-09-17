import discord
from discord.ext import commands
from typing import Optional

from database import get_user_data, update_rupiah, set_rupiah
from utils import create_error_embed, create_success_embed, format_rupiah

class AdminCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='give', hidden=True)
    @commands.has_permissions(administrator=True)
    async def give_rupiah(self, ctx, user: discord.Member, amount: int):
        """Admin: Give rupiah to a user"""
        await update_rupiah(user.id, amount)
        embed = discord.Embed(title="💰 Admin Transaction", color=0x4ecdc4)
        embed.add_field(name="Recipient", value=user.display_name, inline=True)
        embed.add_field(name="Amount", value=format_rupiah(amount), inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='take', hidden=True)
    @commands.has_permissions(administrator=True)
    async def take_rupiah(self, ctx, user: discord.Member, amount: int):
        """Admin: Take rupiah from a user"""
        await update_rupiah(user.id, -amount)
        embed = discord.Embed(title="💸 Admin Transaction", color=0xff6b6b)
        embed.add_field(name="Target", value=user.display_name, inline=True)
        embed.add_field(name="Amount Taken", value=format_rupiah(amount), inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='setbalance', hidden=True)
    @commands.has_permissions(administrator=True)
    async def set_balance(self, ctx, user: discord.Member, amount: int):
        """Admin: Set user's rupiah balance"""
        await set_rupiah(user.id, amount)
        embed = discord.Embed(title="⚖️ Balance Set", color=0xffd93d)
        embed.add_field(name="User", value=user.display_name, inline=True)
        embed.add_field(name="New Balance", value=format_rupiah(amount), inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='kick')
    @commands.has_permissions(kick_members=True)
    async def kick_member(self, ctx, member: discord.Member, *, reason: Optional[str] = None):
        """Kick a member from the server"""
        kick_reason = reason or "No reason provided"
        await member.kick(reason=kick_reason)
        embed = discord.Embed(title="👢 Member Kicked", color=0xff6b6b)
        embed.add_field(name="User", value=f"{member.display_name} ({member})", inline=True)
        embed.add_field(name="Reason", value=kick_reason, inline=False)
        embed.add_field(name="Kicked by", value=ctx.author.display_name, inline=True)
        await ctx.send(embed=embed)

    @commands.command(name='ban')
    @commands.has_permissions(ban_members=True)
    async def ban_member(self, ctx, member: discord.Member, *, reason: Optional[str] = None):
        """Ban a member from the server"""
        ban_reason = reason or "No reason provided"
        await member.ban(reason=ban_reason)
        embed = discord.Embed(title="🔨 Member Banned", color=0xff0000)
        embed.add_field(name="User", value=f"{member.display_name} ({member})", inline=True)
        embed.add_field(name="Reason", value=ban_reason, inline=False)
        embed.add_field(name="Banned by", value=ctx.author.display_name, inline=True)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(AdminCommands(bot))