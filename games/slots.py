import discord
import random
import asyncio
from typing import Dict, Tuple

from database import get_rupiah, update_rupiah, update_game_stats
from utils import create_error_embed, format_rupiah

async def slots_command(ctx, bet: int):
    """Play the slot machine with 3 reels"""
    # Validation
    if bet <= 0:
        embed = create_error_embed("❌ Invalid Bet", "Bet amount must be positive!")
        await ctx.send(embed=embed)
        return

    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        embed = create_error_embed("❌ Insufficient Funds", f"You don't have enough rupiah! Balance: {format_rupiah(user_rupiah)}")
        await ctx.send(embed=embed)
        return

    # Slot symbols with rarity (weight) and payout (value)
    symbols = {
        "🍒": {"weight": 30, "value": 2},
        "🍋": {"weight": 25, "value": 3},
        "🍉": {"weight": 20, "value": 5},
        "⭐": {"weight": 10, "value": 10},
        "🎲": {"weight": 8, "value": 20},
        "🎁": {"weight": 7, "value": 0},  # scatter
        "💎": {"weight": 1, "value": 50}  # ultra rare
    }

    # Create list of symbols & weights for random.choices
    symbol_list = list(symbols.keys())
    weights = [symbols[s]["weight"] for s in symbol_list]

    # Initialize animation embed
    embed = discord.Embed(title="🎰 SLOT MACHINE 🎰", color=0xffd93d)
    embed.add_field(name="Spinning...", value="🎲 🎲 🎲", inline=False)
    embed.add_field(name="Bet", value=format_rupiah(bet), inline=True)
    message = await ctx.send(embed=embed)

    # Spin reels with animation
    reels = []
    for i in range(3):
        reel = random.choices(symbol_list, weights=weights)[0]
        reels.append(reel)
        display = " ".join(reels + ["🎲"]*(2-i))
        embed.set_field_at(0, name="Spinning...", value=display, inline=False)
        await message.edit(embed=embed)
        await asyncio.sleep(0.8)

    # Calculate scatter & payout
    scatter_count = reels.count("🎁")
    payout = 0
    result_message = ""

    if scatter_count >= 2:
        if scatter_count == 2:
            bonus = bet * random.randint(1, 3)
            payout += bonus
            result_message = f"🎁 SCATTER BONUS! You got {format_rupiah(bonus)}!"
        else:  # scatter_count == 3
            bonus = bet * random.randint(2, 5)
            payout += bonus
            # Free spin
            free_reels = random.choices(symbol_list, weights=weights, k=3)
            free_payout = 0
            if free_reels.count("🎁") < 2:  # Free spin normal
                if free_reels[0] == free_reels[1] == free_reels[2]:
                    free_payout = bet * symbols[free_reels[0]]["value"]
                elif free_reels[0] == free_reels[1] or free_reels[1] == free_reels[2] or free_reels[0] == free_reels[2]:
                    match_symbol = free_reels[0] if free_reels[0] == free_reels[1] or free_reels[0] == free_reels[2] else free_reels[1]
                    free_payout = int(bet * (symbols[match_symbol]["value"]/2))
            payout += free_payout
            result_message = (
                f"🎁🎁🎁 SUPER SCATTER BONUS! +{format_rupiah(bonus)}!\n"
                f"Free Spin → {' | '.join(free_reels)} (Won {format_rupiah(free_payout)})"
            )
    else:
        # Normal payout
        if reels[0] == reels[1] == reels[2]:
            multiplier = symbols[reels[0]]["value"]
            # Ultra rare jackpot x2
            if reels[0] == "💎":
                multiplier *= 2
            payout = bet * multiplier
            result_message = f"🎉 Three {reels[0]}s! Won {format_rupiah(payout)}!"
        elif reels[0] == reels[1] or reels[1] == reels[2] or reels[0] == reels[2]:
            match_symbol = reels[0] if reels[0] == reels[1] or reels[0] == reels[2] else reels[1]
            payout = int(bet * (symbols[match_symbol]["value"]/2))
            result_message = f"🎊 Two {match_symbol}s! Won {format_rupiah(payout)}!"
        else:
            payout = 0
            result_message = f"💸 No Match! Lost {format_rupiah(bet)}."

    # Update balance
    net_change = payout - bet if payout > 0 else -bet
    await update_rupiah(ctx.author.id, net_change)
    await update_game_stats(ctx.author.id, payout > 0, abs(net_change))

    # Send final result embed with appropriate color
    embed_color = 0xff6b6b if payout == 0 else 0x4ecdc4
    embed = discord.Embed(title="🎰 SLOT RESULT 🎰", color=embed_color)
    embed.add_field(name="Result", value=" | ".join(reels), inline=False)
    embed.add_field(name="Info", value=result_message, inline=False)
    await message.edit(embed=embed)