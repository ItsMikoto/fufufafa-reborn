import discord
import random
import asyncio
from typing import List, Tuple

from database import get_rupiah, update_rupiah, update_game_stats
from utils import create_error_embed, format_rupiah

async def horse_race_command(ctx, bet: int, horse: int):
    """Bet on horse racing (horses 1-6)"""
    if bet <= 0:
        embed = create_error_embed("❌ Invalid Bet", "Bet amount must be positive!")
        await ctx.send(embed=embed)
        return
    
    if horse not in range(1, 7):
        embed = create_error_embed("❌ Invalid Horse", "Choose a horse from 1 to 6!")
        await ctx.send(embed=embed)
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        embed = create_error_embed("❌ Insufficient Funds", f"You don't have enough rupiah! Balance: {format_rupiah(user_rupiah)}")
        await ctx.send(embed=embed)
        return
    
    # Horse names and emojis with win probabilities
    horses = [
        ("⚡ Thunder", 2.1, 0.35),
        ("🔥 Lightning", 3.2, 0.25),
        ("💨 Storm", 4.5, 0.18),
        ("✨ Magic", 6.0, 0.12),
        ("🌟 Blaze", 2.8, 0.28),
        ("🚀 Spirit", 5.2, 0.15)
    ]
    
    embed = discord.Embed(title="🏁 Horse Race Starting!", color=0xffd93d)
    embed.description = "The race is about to begin!"
    
    race_field = ""
    for i, (name, odds, prob) in enumerate(horses, 1):
        marker = "👑" if i == horse else "🔸"
        race_field += f"{marker} Horse {i}: {name} (Odds: {odds}:1)\n"
    
    embed.add_field(name="🏁 Horses & Odds", value=race_field, inline=False)
    embed.add_field(name="Your Bet", value=f"{format_rupiah(bet)} on Horse {horse}", inline=True)
    
    message = await ctx.send(embed=embed)
    
    # Simulate race
    await asyncio.sleep(2)
    
    # Race animation
    positions = list(range(1, 7))
    random.shuffle(positions)
    
    for step in range(3):
        race_result = "🏁 **RACE PROGRESS** 🏁\n```\n"
        for i, pos in enumerate(positions, 1):
            progress = "▓" * (step + 1) + "░" * (2 - step)
            race_result += f"Horse {i}: {progress} {horses[i-1][0]}\n"
        race_result += "```"
        
        embed = discord.Embed(title="🏁 Horse Race in Progress!", color=0xffd93d)
        embed.description = race_result
        await message.edit(embed=embed)
        await asyncio.sleep(1.5)
    
    # Determine winner based on probabilities
    probabilities = [horse_data[2] for horse_data in horses]
    winner = random.choices(list(range(1, 7)), weights=probabilities)[0]
    winner_name, odds, prob = horses[winner - 1]
    
    embed = discord.Embed(title="🏁 Race Finished!", color=0x4ecdc4 if winner == horse else 0xff6b6b)
    embed.add_field(name="🥇 Winner", value=f"Horse {winner}: {winner_name}", inline=False)
    
    if winner == horse:
        # Win
        winnings = int(bet * odds)
        net_profit = winnings - bet
        await update_rupiah(ctx.author.id, net_profit)
        await update_game_stats(ctx.author.id, True, net_profit)
        
        embed.add_field(name="🎉 You Won!", value=f"Payout: {format_rupiah(winnings)}\nProfit: {format_rupiah(net_profit)}", inline=True)
        embed.color = 0x4ecdc4
    else:
        # Lose
        await update_rupiah(ctx.author.id, -bet)
        await update_game_stats(ctx.author.id, False, bet)
        
        embed.add_field(name="💸 You Lost!", value=f"Lost: {format_rupiah(bet)}", inline=True)
        embed.color = 0xff6b6b
    
    your_horse_name = horses[horse - 1][0]
    embed.add_field(name="Your Horse", value=f"Horse {horse}: {your_horse_name}", inline=True)
    
    await message.edit(embed=embed)