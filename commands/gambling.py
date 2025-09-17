import discord
from discord.ext import commands

from games.blackjack import blackjack_command
from games.slots import slots_command
from games.horse_race import horse_race_command
from games.minigames import (
    coinflip_command, trivia_command, number_guess_command,
    rock_paper_scissors_command, reaction_game_command
)

class GamblingCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # Basic gambling games
    @commands.command(name='coinflip', aliases=['cf'])
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def coinflip(self, ctx, bet: int, choice: str = ""):
        """Bet rupiah on a coin flip (heads/tails)"""
        await coinflip_command(ctx, bet, choice)

    @commands.command(name='blackjack', aliases=['bj'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def blackjack(self, ctx, bet: int):
        """Play blackjack against the house"""
        await blackjack_command(ctx, bet)

    @commands.command(name='slots', aliases=['slot', 's'])
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def slots(self, ctx, bet: int):
        """Play the slot machine with 3 reels"""
        await slots_command(ctx, bet)

    @commands.command(name='horserace', aliases=['hr'])
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def horse_race(self, ctx, bet: int, horse: int):
        """Bet on horse racing (horses 1-6)"""
        await horse_race_command(ctx, bet, horse)

    # Minigames for earning rupiah
    @commands.command(name='trivia')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def trivia(self, ctx):
        """Answer trivia questions to earn rupiah!"""
        await trivia_command(ctx)

    @commands.command(name='guess')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def number_guess(self, ctx):
        """Guess a number between 1-100 to win rupiah!"""
        await number_guess_command(ctx)

    @commands.command(name='rps')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def rock_paper_scissors(self, ctx):
        """Play Rock Paper Scissors against the bot!"""
        await rock_paper_scissors_command(ctx)

    @commands.command(name='reaction')
    @commands.cooldown(1, 4, commands.BucketType.user)
    async def reaction_game(self, ctx):
        """Test your reaction time!"""
        await reaction_game_command(ctx)

async def setup(bot):
    await bot.add_cog(GamblingCommands(bot))