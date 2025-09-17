import discord
from discord.ext import commands

class HelpCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='commands', aliases=['cmd'])
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def help_command(self, ctx):
        """Show available commands"""
        embed = discord.Embed(title="🎰 Rupiah Casino Bot Commands", color=0xffd700)
        
        # Currency commands
        currency_cmds = """
`!balance` - Check your rupiah and VIP status
`!daily` - Claim daily rupiah reward
`!leaderboard` - Top rupiah holders
        """
        embed.add_field(name="💰 Currency", value=currency_cmds, inline=False)
        embed.add_field(name="🔥 Daily Streak", value="Login daily for streak bonuses!\nUp to 3x multiplier at 7+ days!", inline=False)
        
        # Gambling commands
        gambling_cmds = """
`!coinflip <bet> <heads/tails>` - Coin flip betting
`!blackjack <bet>` - Blackjack (use 🃏/✋ reactions)
`!slots <bet>` - Slot machine game
`!horserace <bet> <horse 1-6>` - Horse racing
        """
        embed.add_field(name="🎲 Gambling", value=gambling_cmds, inline=False)
        
        # Minigames commands
        minigame_cmds = """
`!trivia` - Answer trivia questions (up to 750 Rp)
`!guess` - Number guessing game (up to 800 Rp)
`!rps` - Rock Paper Scissors (up to 400 Rp)
`!reaction` - Reaction time test (up to 600 Rp)
        """
        embed.add_field(name="🎮 Minigames", value=minigame_cmds, inline=False)
        
        # PvP commands
        pvp_cmds = """
`!rob <user>` - Attempt to steal rupiah from another user
(VIP Level 3+ users are immune to robbery)
        """
        embed.add_field(name="⚔️ PvP", value=pvp_cmds, inline=False)
        
        # VIP & Loans
        vip_cmds = """
`!vip` - Check VIP status and benefits
`!loan <amount>` - Request loan (VIP required)
`!repay [amount]` - Repay loan
        """
        embed.add_field(name="👑 VIP & Loans", value=vip_cmds, inline=False)
        
        if ctx.author.guild_permissions.administrator:
            admin_cmds = """
`!give <user> <amount>` - Give rupiah
`!take <user> <amount>` - Take rupiah
`!setbalance <user> <amount>` - Set balance
`!kick <user> [reason]` - Kick member
`!ban <user> [reason]` - Ban member
            """
            embed.add_field(name="⚙️ Admin Only", value=admin_cmds, inline=False)
        
        embed.set_footer(text="🎆 Good luck gambling!")
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(HelpCommands(bot))