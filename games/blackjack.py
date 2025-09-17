import discord
from discord.ext import commands
import asyncio
import random
from typing import Dict, List, Tuple, Optional

from database import get_rupiah, update_rupiah, update_game_stats
from utils import create_error_embed, create_success_embed, format_rupiah, shuffle_deck

class BlackjackGame:
    def __init__(self):
        self.deck = shuffle_deck()
        self.player_hand = []
        self.dealer_hand = []
        self.bet = 0
        
    def deal_card(self) -> Tuple[str, str]:
        """Deal one card from the deck"""
        return self.deck.pop()
    
    def hand_value(self, hand: List[Tuple[str, str]]) -> int:
        """Calculate the value of a hand"""
        value = 0
        aces = 0
        for card in hand:
            rank = card[0]
            if rank in ['J', 'Q', 'K']:
                value += 10
            elif rank == 'A':
                aces += 1
                value += 11
            else:
                value += int(rank)
        
        while value > 21 and aces:
            value -= 10
            aces -= 1
        
        return value
    
    def format_hand(self, hand: List[Tuple[str, str]], hide_first: bool = False) -> str:
        """Format hand for display"""
        if hide_first and len(hand) > 1:
            return f"🎴 {hand[1][0]}{hand[1][1]} + Hidden"
        return " ".join(f"{card[0]}{card[1]}" for card in hand)

# Store active games
active_blackjack_games: Dict[int, BlackjackGame] = {}

async def blackjack_command(ctx, bet: int):
    """Play blackjack against the house"""
    if bet <= 0:
        embed = create_error_embed("❌ Invalid Bet", "Bet amount must be positive!")
        await ctx.send(embed=embed)
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        embed = create_error_embed("❌ Insufficient Funds", f"You don't have enough rupiah! Balance: {format_rupiah(user_rupiah)}")
        await ctx.send(embed=embed)
        return
    
    if ctx.author.id in active_blackjack_games:
        embed = create_error_embed("❌ Game Active", "You already have an active blackjack game!")
        await ctx.send(embed=embed)
        return
    
    game = BlackjackGame()
    game.bet = bet
    
    # Deal initial cards
    game.player_hand = [game.deal_card(), game.deal_card()]
    game.dealer_hand = [game.deal_card(), game.deal_card()]
    
    active_blackjack_games[ctx.author.id] = game
    
    player_value = game.hand_value(game.player_hand)
    
    embed = discord.Embed(title="🃏 Blackjack Game Started!", color=0x2f3136)
    embed.add_field(name="Your Hand", 
                   value=f"{game.format_hand(game.player_hand)} (Value: {player_value})", 
                   inline=False)
    embed.add_field(name="Dealer Hand", 
                   value=f"{game.format_hand(game.dealer_hand, hide_first=True)}", 
                   inline=False)
    embed.add_field(name="Bet", value=format_rupiah(bet), inline=True)
    
    if player_value == 21:
        # Blackjack!
        await handle_blackjack_end(ctx, "blackjack")
        return
    
    embed.set_footer(text="React with 🃏 to HIT or ✋ to STAND")
    message = await ctx.send(embed=embed)
    await message.add_reaction("🃏")
    await message.add_reaction("✋")
    
    # Wait for user reaction
    await handle_blackjack_reactions(ctx, message, game)

async def handle_blackjack_reactions(ctx, message, game):
    """Handle blackjack reactions for hit/stand"""
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in ["🃏", "✋"] and reaction.message.id == message.id
    
    while ctx.author.id in active_blackjack_games:
        try:
            reaction, user = await ctx.bot.wait_for('reaction_add', timeout=60.0, check=check)
            await message.remove_reaction(reaction.emoji, user)
            
            if str(reaction.emoji) == "🃏":  # Hit
                game.player_hand.append(game.deal_card())
                player_value = game.hand_value(game.player_hand)
                
                embed = discord.Embed(title="🃏 Card Drawn!", color=0x2f3136)
                embed.add_field(name="Your Hand", 
                               value=f"{game.format_hand(game.player_hand)} (Value: {player_value})", 
                               inline=False)
                embed.add_field(name="Dealer Hand", 
                               value=f"{game.format_hand(game.dealer_hand, hide_first=True)}", 
                               inline=False)
                
                if player_value > 21:
                    embed.set_footer(text="💥 BUST! You went over 21!")
                    await message.edit(embed=embed)
                    await message.clear_reactions()
                    await handle_blackjack_end(ctx, "bust")
                    return
                elif player_value == 21:
                    embed.set_footer(text="🎯 Perfect 21!")
                    await message.edit(embed=embed)
                    await message.clear_reactions()
                    await handle_blackjack_end(ctx, "21")
                    return
                else:
                    embed.set_footer(text="React with 🃏 to HIT or ✋ to STAND")
                    await message.edit(embed=embed)
                    
            elif str(reaction.emoji) == "✋":  # Stand
                await message.clear_reactions()
                await handle_blackjack_end(ctx, "stand")
                return
                
        except asyncio.TimeoutError:
            embed = discord.Embed(title="⏰ Blackjack Game Timed Out!", color=0xff6b6b)
            embed.description = "You took too long to make a decision. Game cancelled."
            await message.edit(embed=embed)
            await message.clear_reactions()
            if ctx.author.id in active_blackjack_games:
                del active_blackjack_games[ctx.author.id]
            return

async def handle_blackjack_end(ctx, reason):
    """Handle the end of a blackjack game"""
    game = active_blackjack_games[ctx.author.id]
    player_value = game.hand_value(game.player_hand)
    
    # Dealer plays if player didn't bust
    if reason != "bust":
        while game.hand_value(game.dealer_hand) < 17:
            game.dealer_hand.append(game.deal_card())
    
    dealer_value = game.hand_value(game.dealer_hand)
    
    embed = discord.Embed(title="🃏 Blackjack Game Over!", color=0x2f3136)
    embed.add_field(name="Your Final Hand", 
                   value=f"{game.format_hand(game.player_hand)} (Value: {player_value})", 
                   inline=False)
    embed.add_field(name="Dealer Final Hand", 
                   value=f"{game.format_hand(game.dealer_hand)} (Value: {dealer_value})", 
                   inline=False)
    
    # Determine winner
    bet = game.bet
    if reason == "bust":
        result = "lose"
        embed.add_field(name="💸 Result", value=f"You BUST! Lost {format_rupiah(bet)}", inline=False)
        embed.color = 0xff6b6b
    elif reason == "blackjack" and len(game.player_hand) == 2:
        if dealer_value == 21 and len(game.dealer_hand) == 2:
            result = "tie"
            embed.add_field(name="🤝 Result", value="Push! Both blackjack", inline=False)
            embed.color = 0xffd93d
        else:
            result = "blackjack"
            winnings = int(bet * 2.5)
            embed.add_field(name="🎉 Result", value=f"BLACKJACK! Won {format_rupiah(winnings)}", inline=False)
            embed.color = 0x4ecdc4
    elif dealer_value > 21:
        result = "win"
        winnings = bet * 2
        embed.add_field(name="🎉 Result", value=f"Dealer BUST! Won {format_rupiah(winnings)}", inline=False)
        embed.color = 0x4ecdc4
    elif player_value > dealer_value:
        result = "win"
        winnings = bet * 2
        embed.add_field(name="🎉 Result", value=f"You Win! Won {format_rupiah(winnings)}", inline=False)
        embed.color = 0x4ecdc4
    elif player_value < dealer_value:
        result = "lose"
        embed.add_field(name="💸 Result", value=f"You Lose! Lost {format_rupiah(bet)}", inline=False)
        embed.color = 0xff6b6b
    else:
        result = "tie"
        embed.add_field(name="🤝 Result", value="Push! It's a tie", inline=False)
        embed.color = 0xffd93d
    
    # Update rupiah
    if result == "lose":
        await update_rupiah(ctx.author.id, -bet)
        await update_game_stats(ctx.author.id, False, bet)
    elif result == "win":
        winnings = bet * 2
        await update_rupiah(ctx.author.id, winnings - bet)
        await update_game_stats(ctx.author.id, True, winnings - bet)
    elif result == "blackjack":
        winnings = int(bet * 2.5)
        await update_rupiah(ctx.author.id, winnings - bet)
        await update_game_stats(ctx.author.id, True, winnings - bet)
    
    del active_blackjack_games[ctx.author.id]
    await ctx.send(embed=embed)