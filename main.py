import discord
from discord.ext import commands
import sqlite3
import asyncio
import random
import datetime
import json
from typing import Optional

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Database setup
def init_database():
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    
    # Users table for rupiah currency and stats
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        rupiah INTEGER DEFAULT 1000,
        daily_last_claim TEXT,
        daily_streak INTEGER DEFAULT 0,
        total_winnings INTEGER DEFAULT 0,
        total_losses INTEGER DEFAULT 0,
        games_played INTEGER DEFAULT 0,
        vip_level INTEGER DEFAULT 0,
        loan_amount INTEGER DEFAULT 0,
        loan_due_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Loans table for tracking loan history
    c.execute('''CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount INTEGER,
        interest_rate REAL,
        due_date TEXT,
        status TEXT DEFAULT 'active',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    conn.commit()
    conn.close()

# Database utility functions
async def get_user_data(user_id):
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    result = c.fetchone()
    if not result:
        c.execute('INSERT INTO users (user_id) VALUES (?)', (user_id,))
        conn.commit()
        c.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        result = c.fetchone()
    conn.close()
    return result

async def update_rupiah(user_id, amount):
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET rupiah = rupiah + ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

async def set_rupiah(user_id, amount):
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET rupiah = ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

async def get_rupiah(user_id):
    user_data = await get_user_data(user_id)
    return user_data[1]

# Bot events
@bot.event
async def on_ready():
    print(f'{bot.user} has started and is ready for gambling!')
    await bot.change_presence(activity=discord.Game(name="🎰 Rupiah Casino"))

# Currency Commands
@bot.command(name='balance', aliases=['bal', 'money'])
@commands.cooldown(1, 3, commands.BucketType.user)
async def balance(ctx):
    """Check your rupiah balance"""
    rupiah = await get_rupiah(ctx.author.id)
    user_data = await get_user_data(ctx.author.id)
    vip_level = user_data[6]
    vip_emoji = ["", "🥉", "🥈", "🥇", "💎", "👑"][min(vip_level, 5)]
    
    embed = discord.Embed(title=f"💰 {ctx.author.display_name}'s Wallet", color=0x00ff00)
    embed.add_field(name="Rupiah Balance", value=f"💵 {rupiah:,} Rp", inline=False)
    embed.add_field(name="VIP Status", value=f"{vip_emoji} Level {vip_level}", inline=True)
    
    if user_data[7] > 0:  # loan_amount
        embed.add_field(name="💸 Active Loan", value=f"{user_data[7]:,} Rp", inline=True)
    
    await ctx.send(embed=embed)

@bot.command(name='daily')
@commands.cooldown(1, 5, commands.BucketType.user)
async def daily_reward(ctx):
    """Claim your daily rupiah reward with streak bonuses!"""
    user_data = await get_user_data(ctx.author.id)
    last_claim = user_data[2]
    current_streak = user_data[3] or 0
    
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
    
    if last_claim == today:
        embed = discord.Embed(title="⏰ Already Claimed!", 
                            description="You've already claimed your daily reward today!", 
                            color=0xff6b6b)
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
    vip_level = user_data[6]
    vip_bonus = vip_level * 100
    
    # Streak bonus: +50% per day up to 300% (7 days)
    streak_multiplier = min(1 + (new_streak - 1) * 0.5, 3.0)
    streak_bonus = int((base_reward + vip_bonus) * (streak_multiplier - 1))
    total_reward = int((base_reward + vip_bonus) * streak_multiplier)
    
    await update_rupiah(ctx.author.id, total_reward)
    
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET daily_last_claim = ?, daily_streak = ? WHERE user_id = ?', 
             (today, new_streak, str(ctx.author.id)))
    conn.commit()
    conn.close()
    
    embed = discord.Embed(title="🎁 Daily Reward Claimed!", color=0x4ecdc4)
    embed.add_field(name="Base Reward", value=f"💵 {base_reward:,} Rp", inline=True)
    
    if vip_bonus > 0:
        embed.add_field(name="VIP Bonus", value=f"✨ +{vip_bonus:,} Rp", inline=True)
    
    if new_streak > 1:
        embed.add_field(name="🔥 Streak Bonus!", value=f"Day {new_streak} (+{streak_bonus:,} Rp)", inline=True)
        if new_streak >= 7:
            embed.add_field(name="🏆 Achievement!", value="7+ Day Streak Master!", inline=False)
    
    embed.add_field(name="Total Reward", value=f"💰 {total_reward:,} Rp", inline=False)
    embed.set_footer(text=f"Current streak: {new_streak} days. Keep it up!")
    
    await ctx.send(embed=embed)

# Basic Gambling Commands
@bot.command(name='coinflip', aliases=['cf'])
@commands.cooldown(1, 4, commands.BucketType.user)
async def coinflip(ctx, bet: int, choice: str = None):
    """Bet rupiah on a coin flip (heads/tails)"""
    if bet <= 0:
        await ctx.send("❌ Bet amount must be positive!")
        return
    
    if choice not in ['heads', 'tails', 'h', 't']:
        await ctx.send("❌ Choose 'heads' or 'tails' (or 'h'/'t')!")
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        await ctx.send(f"❌ You don't have enough rupiah! Balance: {user_rupiah:,} Rp")
        return
    
    # Flip the coin
    result = random.choice(['heads', 'tails'])
    user_choice = 'heads' if choice.lower() in ['heads', 'h'] else 'tails'
    
    embed = discord.Embed(title="🪙 Coin Flip", color=0xffd93d)
    embed.add_field(name="Your Choice", value=f"{user_choice.capitalize()}", inline=True)
    embed.add_field(name="Result", value=f"{result.capitalize()}", inline=True)
    
    if result == user_choice:
        # Win
        winnings = int(bet * 1.9)  # House edge
        await update_rupiah(ctx.author.id, winnings - bet)
        embed.add_field(name="🎉 You Won!", value=f"💵 +{winnings:,} Rp", inline=False)
        embed.color = 0x4ecdc4
        game_profit = winnings - bet
    else:
        # Lose
        await update_rupiah(ctx.author.id, -bet)
        embed.add_field(name="💸 You Lost!", value=f"💵 -{bet:,} Rp", inline=False)
        embed.color = 0xff6b6b
        game_profit = -bet
    
    await ctx.send(embed=embed)
    await update_game_stats(ctx.author.id, result == user_choice, abs(game_profit))

# Blackjack Game
class BlackjackGame:
    def __init__(self):
        self.deck = self.create_deck()
        self.player_hand = []
        self.dealer_hand = []
        self.bet = 0
        
    def create_deck(self):
        suits = ['♠', '♥', '♦', '♣']
        ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
        deck = [(rank, suit) for suit in suits for rank in ranks]
        random.shuffle(deck)
        return deck
    
    def deal_card(self):
        return self.deck.pop()
    
    def hand_value(self, hand):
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
    
    def format_hand(self, hand, hide_first=False):
        if hide_first and len(hand) > 1:
            return f"🎴 {hand[1][0]}{hand[1][1]} + Hidden"
        return " ".join(f"{card[0]}{card[1]}" for card in hand)

active_blackjack_games = {}

@bot.command(name='blackjack', aliases=['bj'])
@commands.cooldown(1, 5, commands.BucketType.user)
async def blackjack(ctx, bet: int):
    """Play blackjack against the house"""
    if bet <= 0:
        await ctx.send("❌ Bet amount must be positive!")
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        await ctx.send(f"❌ You don't have enough rupiah! Balance: {user_rupiah:,} Rp")
        return
    
    if ctx.author.id in active_blackjack_games:
        await ctx.send("❌ You already have an active blackjack game!")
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
    embed.add_field(name="Bet", value=f"💵 {bet:,} Rp", inline=True)
    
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
            reaction, user = await bot.wait_for('reaction_add', timeout=60.0, check=check)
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
        embed.add_field(name="💸 Result", value=f"You BUST! Lost {bet:,} Rp", inline=False)
        embed.color = 0xff6b6b
    elif reason == "blackjack" and len(game.player_hand) == 2:
        if dealer_value == 21 and len(game.dealer_hand) == 2:
            result = "tie"
            embed.add_field(name="🤝 Result", value="Push! Both blackjack", inline=False)
            embed.color = 0xffd93d
        else:
            result = "blackjack"
            winnings = int(bet * 2.5)
            embed.add_field(name="🎉 Result", value=f"BLACKJACK! Won {winnings:,} Rp", inline=False)
            embed.color = 0x4ecdc4
    elif dealer_value > 21:
        result = "win"
        winnings = bet * 2
        embed.add_field(name="🎉 Result", value=f"Dealer BUST! Won {winnings:,} Rp", inline=False)
        embed.color = 0x4ecdc4
    elif player_value > dealer_value:
        result = "win"
        winnings = bet * 2
        embed.add_field(name="🎉 Result", value=f"You Win! Won {winnings:,} Rp", inline=False)
        embed.color = 0x4ecdc4
    elif player_value < dealer_value:
        result = "lose"
        embed.add_field(name="💸 Result", value=f"You Lose! Lost {bet:,} Rp", inline=False)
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

# Slots Game
@bot.command(name='slots', aliases=['slot'])
@commands.cooldown(1, 4, commands.BucketType.user)
async def slots_game(ctx, bet: int):
    """Play the slot machine!"""
    if bet <= 0:
        await ctx.send("❌ Bet amount must be positive!")
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        await ctx.send(f"❌ You don't have enough rupiah! Balance: {user_rupiah:,} Rp")
        return
    
    # Slot symbols with different rarities
    symbols = {
        "🍒": {"weight": 30, "value": 2},
        "🍋": {"weight": 25, "value": 3},
        "🍊": {"weight": 20, "value": 4},
        "🍇": {"weight": 15, "value": 5},
        "🔔": {"weight": 8, "value": 10},
        "⭐": {"weight": 2, "value": 50}
    }
    
    symbol_list = []
    weights = []
    for symbol, data in symbols.items():
        symbol_list.append(symbol)
        weights.append(data["weight"])
    
    # Spinning animation
    embed = discord.Embed(title="🎰 SLOT MACHINE 🎰", color=0xffd93d)
    embed.add_field(name="Spinning...", value="🎲 🎲 🎲", inline=False)
    embed.add_field(name="Bet", value=f"💵 {bet:,} Rp", inline=True)
    
    message = await ctx.send(embed=embed)
    await asyncio.sleep(1)
    
    # Spin the reels
    reel1 = random.choices(symbol_list, weights=weights)[0]
    embed.set_field_at(0, name="Spinning...", value=f"{reel1} 🎲 🎲", inline=False)
    await message.edit(embed=embed)
    await asyncio.sleep(0.8)
    
    reel2 = random.choices(symbol_list, weights=weights)[0]
    embed.set_field_at(0, name="Spinning...", value=f"{reel1} {reel2} 🎲", inline=False)
    await message.edit(embed=embed)
    await asyncio.sleep(0.8)
    
    reel3 = random.choices(symbol_list, weights=weights)[0]
    result = [reel1, reel2, reel3]
    
    embed = discord.Embed(title="🎰 SLOT MACHINE RESULT 🎰", color=0x2f3136)
    embed.add_field(name="Result", value=f"{reel1} {reel2} {reel3}", inline=False)
    
    # Calculate winnings
    winnings = 0
    if result[0] == result[1] == result[2]:  # Three of a kind
        multiplier = symbols[result[0]]["value"]
        winnings = bet * multiplier
        embed.add_field(name="🎉 JACKPOT!", value=f"Three {result[0]}s!", inline=False)
        embed.add_field(name="Won", value=f"💵 +{winnings - bet:,} Rp (x{multiplier})", inline=True)
        embed.color = 0x4ecdc4
    elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:  # Two of a kind
        # Find the matching pair
        if result[0] == result[1]:
            match_symbol = result[0]
        elif result[1] == result[2]:
            match_symbol = result[1]
        else:
            match_symbol = result[0]
        
        multiplier = max(1.5, symbols[match_symbol]["value"] * 0.3)
        winnings = int(bet * multiplier)
        embed.add_field(name="🎊 Two of a Kind!", value=f"Two {match_symbol}s!", inline=False)
        embed.add_field(name="Won", value=f"💵 +{winnings - bet:,} Rp (x{multiplier:.1f})", inline=True)
        embed.color = 0xffd93d
    else:  # No match
        embed.add_field(name="💸 No Match", value="Better luck next time!", inline=False)
        embed.add_field(name="Lost", value=f"💵 -{bet:,} Rp", inline=True)
        embed.color = 0xff6b6b
    
    # Update rupiah
    if winnings > 0:
        profit = winnings - bet
        await update_rupiah(ctx.author.id, profit)
        await update_game_stats(ctx.author.id, True, profit)
    else:
        await update_rupiah(ctx.author.id, -bet)
        await update_game_stats(ctx.author.id, False, bet)
    
    await message.edit(embed=embed)

# Horse Racing
@bot.command(name='horserace', aliases=['hr'])
@commands.cooldown(1, 5, commands.BucketType.user)
async def horse_race(ctx, bet: int, horse: int):
    """Bet on horse racing (horses 1-6)"""
    if bet <= 0:
        await ctx.send("❌ Bet amount must be positive!")
        return
    
    if horse not in range(1, 7):
        await ctx.send("❌ Choose a horse from 1 to 6!")
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        await ctx.send(f"❌ You don't have enough rupiah! Balance: {user_rupiah:,} Rp")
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
    embed.add_field(name="Your Bet", value=f"💵 {bet:,} Rp on Horse {horse}", inline=True)
    
    message = await ctx.send(embed=embed)
    
    # Simulate race
    await asyncio.sleep(2)
    
    # Race animation
    positions = list(range(1, 7))
    random.shuffle(positions)
    
    race_result = ""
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
    probabilities = [horse[2] for horse in horses]
    winner = random.choices(list(range(1, 7)), weights=probabilities)[0]
    winner_name, odds, prob = horses[winner - 1]
    
    embed = discord.Embed(title="🏁 Race Finished!", color=0x4ecdc4 if winner == horse else 0xff6b6b)
    embed.add_field(name="🥇 Winner", value=f"Horse {winner}: {winner_name}", inline=False)
    embed.add_field(name="Your Horse", value=f"Horse {horse}: {horses[horse-1][0]}", inline=True)
    
    if winner == horse:
        # Win!
        winnings = int(bet * horses[horse-1][1])
        profit = winnings - bet
        await update_rupiah(ctx.author.id, profit)
        embed.add_field(name="🎉 You Won!", value=f"💵 +{profit:,} Rp", inline=False)
        embed.color = 0x4ecdc4
        await update_game_stats(ctx.author.id, True, profit)
    else:
        # Lose
        await update_rupiah(ctx.author.id, -bet)
        embed.add_field(name="💸 You Lost!", value=f"💵 -{bet:,} Rp", inline=False)
        embed.color = 0xff6b6b
        await update_game_stats(ctx.author.id, False, bet)
    
    await message.edit(embed=embed)

# VIP System
async def check_vip_upgrade(user_id):
    """Check if user should be upgraded to higher VIP level"""
    user_data = await get_user_data(user_id)
    total_winnings = user_data[3]
    current_vip = user_data[6]
    
    # VIP level thresholds
    vip_thresholds = [0, 10000, 50000, 200000, 1000000, 5000000]
    new_vip = 0
    
    for level, threshold in enumerate(vip_thresholds):
        if total_winnings >= threshold:
            new_vip = level
    
    if new_vip > current_vip:
        conn = sqlite3.connect('gambling_bot.db')
        c = conn.cursor()
        c.execute('UPDATE users SET vip_level = ? WHERE user_id = ?', (new_vip, user_id))
        conn.commit()
        conn.close()
        return new_vip
    return None

@bot.command(name='vip')
@commands.cooldown(1, 3, commands.BucketType.user)
async def vip_status(ctx):
    """Check your VIP status and benefits"""
    user_data = await get_user_data(ctx.author.id)
    vip_level = user_data[6]
    total_winnings = user_data[3]
    
    vip_emojis = ["", "🥉", "🥈", "🥇", "💎", "👑"]
    vip_names = ["Regular", "Bronze", "Silver", "Gold", "Diamond", "Royal"]
    vip_thresholds = [0, 10000, 50000, 200000, 1000000, 5000000]
    
    current_emoji = vip_emojis[min(vip_level, 5)]
    current_name = vip_names[min(vip_level, 5)]
    
    embed = discord.Embed(title=f"{current_emoji} VIP Status", color=0xffd700)
    embed.add_field(name="Current Level", value=f"{current_name} (Level {vip_level})", inline=True)
    embed.add_field(name="Total Winnings", value=f"{total_winnings:,} Rp", inline=True)
    
    # Benefits
    daily_bonus = vip_level * 100
    bet_limit_multiplier = 1 + (vip_level * 0.5)
    
    benefits = f"• Daily Bonus: +{daily_bonus} Rp\n"
    benefits += f"• Bet Limit: {bet_limit_multiplier}x normal\n"
    benefits += f"• Loan Access: {'Yes' if vip_level >= 1 else 'No'}\n"
    
    embed.add_field(name="🎁 VIP Benefits", value=benefits, inline=False)
    
    # Next level
    if vip_level < 5:
        next_threshold = vip_thresholds[vip_level + 1]
        needed = next_threshold - total_winnings
        embed.add_field(name="Next Level", 
                       value=f"{vip_emojis[vip_level + 1]} {vip_names[vip_level + 1]}\nNeed: {needed:,} more Rp", 
                       inline=True)
    
    await ctx.send(embed=embed)

# Loan System
@bot.command(name='loan')
@commands.cooldown(1, 5, commands.BucketType.user)
async def request_loan(ctx, amount: int):
    """Request a loan (VIP level 1+ required)"""
    if amount <= 0:
        await ctx.send("❌ Loan amount must be positive!")
        return
    
    user_data = await get_user_data(ctx.author.id)
    vip_level = user_data[6]
    current_loan = user_data[7]
    
    if vip_level < 1:
        await ctx.send("❌ You need VIP Bronze level or higher to request loans!")
        return
    
    if current_loan > 0:
        await ctx.send(f"❌ You already have an active loan of {current_loan:,} Rp!")
        return
    
    # Loan limits based on VIP level
    max_loans = [0, 5000, 15000, 50000, 200000, 1000000]
    max_loan = max_loans[min(vip_level, 5)]
    
    if amount > max_loan:
        await ctx.send(f"❌ Maximum loan for your VIP level: {max_loan:,} Rp")
        return
    
    # Interest rate based on VIP level (lower VIP = higher interest)
    interest_rates = [0.0, 0.20, 0.15, 0.12, 0.10, 0.08]
    interest_rate = interest_rates[min(vip_level, 5)]
    
    # Loan duration: 7 days
    due_date = (datetime.datetime.now() + datetime.timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
    total_repayment = int(amount * (1 + interest_rate))
    
    embed = discord.Embed(title="💰 Loan Application", color=0xffd93d)
    embed.add_field(name="Loan Amount", value=f"{amount:,} Rp", inline=True)
    embed.add_field(name="Interest Rate", value=f"{interest_rate*100}%", inline=True)
    embed.add_field(name="Total Repayment", value=f"{total_repayment:,} Rp", inline=True)
    embed.add_field(name="Due Date", value=due_date, inline=False)
    embed.set_footer(text="React with ✅ to confirm or ❌ to cancel")
    
    message = await ctx.send(embed=embed)
    await message.add_reaction("✅")
    await message.add_reaction("❌")
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in ["✅", "❌"] and reaction.message.id == message.id
    
    try:
        reaction, user = await bot.wait_for('reaction_add', timeout=30.0, check=check)
        if str(reaction.emoji) == "✅":
            # Approve loan
            await update_rupiah(ctx.author.id, amount)
            
            conn = sqlite3.connect('gambling_bot.db')
            c = conn.cursor()
            c.execute('UPDATE users SET loan_amount = ?, loan_due_date = ? WHERE user_id = ?', 
                     (total_repayment, due_date, ctx.author.id))
            c.execute('INSERT INTO loans (user_id, amount, interest_rate, due_date) VALUES (?, ?, ?, ?)',
                     (ctx.author.id, amount, interest_rate, due_date))
            conn.commit()
            conn.close()
            
            embed = discord.Embed(title="✅ Loan Approved!", color=0x4ecdc4)
            embed.add_field(name="Received", value=f"{amount:,} Rp", inline=True)
            embed.add_field(name="Must Repay", value=f"{total_repayment:,} Rp", inline=True)
            embed.set_footer(text=f"Due: {due_date}")
            
        else:
            embed = discord.Embed(title="❌ Loan Cancelled", color=0xff6b6b)
            
    except asyncio.TimeoutError:
        embed = discord.Embed(title="⏰ Loan Application Expired", color=0xff6b6b)
    
    await message.edit(embed=embed)
    await message.clear_reactions()

@bot.command(name='repay')
@commands.cooldown(1, 3, commands.BucketType.user)
async def repay_loan(ctx, amount: Optional[int] = None):
    """Repay your loan (full amount if no amount specified)"""
    user_data = await get_user_data(ctx.author.id)
    loan_amount = user_data[7] or 0
    
    if loan_amount <= 0:
        await ctx.send("❌ You don't have any active loans!")
        return
    
    if amount is None:
        amount = loan_amount
    
    if amount <= 0:
        await ctx.send("❌ Repayment amount must be positive!")
        return
    
    if amount > loan_amount:
        amount = loan_amount
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if amount > user_rupiah:
        await ctx.send(f"❌ You don't have enough rupiah! Balance: {user_rupiah:,} Rp")
        return
    
    # Process repayment
    await update_rupiah(ctx.author.id, -amount)
    new_loan_amount = loan_amount - amount
    
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    if new_loan_amount <= 0:
        c.execute('UPDATE users SET loan_amount = 0, loan_due_date = NULL WHERE user_id = ?', (ctx.author.id,))
        embed = discord.Embed(title="✅ Loan Fully Repaid!", color=0x4ecdc4)
        embed.add_field(name="Paid", value=f"{amount:,} Rp", inline=True)
        embed.add_field(name="Status", value="Loan Cleared! 🎉", inline=True)
    else:
        c.execute('UPDATE users SET loan_amount = ? WHERE user_id = ?', (new_loan_amount, ctx.author.id))
        embed = discord.Embed(title="💰 Partial Repayment", color=0xffd93d)
        embed.add_field(name="Paid", value=f"{amount:,} Rp", inline=True)
        embed.add_field(name="Remaining", value=f"{new_loan_amount:,} Rp", inline=True)
    
    conn.commit()
    conn.close()
    
    await ctx.send(embed=embed)

# Admin Commands
@bot.command(name='give', hidden=True)
@commands.has_permissions(administrator=True)
async def give_rupiah(ctx, user: discord.Member, amount: int):
    """Admin: Give rupiah to a user"""
    await update_rupiah(user.id, amount)
    embed = discord.Embed(title="💰 Admin Transaction", color=0x4ecdc4)
    embed.add_field(name="Recipient", value=user.display_name, inline=True)
    embed.add_field(name="Amount", value=f"{amount:,} Rp", inline=True)
    await ctx.send(embed=embed)

@bot.command(name='take', hidden=True)
@commands.has_permissions(administrator=True)
async def take_rupiah(ctx, user: discord.Member, amount: int):
    """Admin: Take rupiah from a user"""
    await update_rupiah(user.id, -amount)
    embed = discord.Embed(title="💸 Admin Transaction", color=0xff6b6b)
    embed.add_field(name="Target", value=user.display_name, inline=True)
    embed.add_field(name="Amount Removed", value=f"{amount:,} Rp", inline=True)
    await ctx.send(embed=embed)

@bot.command(name='setbalance', hidden=True)
@commands.has_permissions(administrator=True)
async def set_balance(ctx, user: discord.Member, amount: int):
    """Admin: Set a user's rupiah balance"""
    await set_rupiah(user.id, amount)
    embed = discord.Embed(title="⚖️ Admin Balance Set", color=0xffd93d)
    embed.add_field(name="User", value=user.display_name, inline=True)
    embed.add_field(name="New Balance", value=f"{amount:,} Rp", inline=True)
    await ctx.send(embed=embed)

@bot.command(name='kick')
@commands.has_permissions(kick_members=True)
async def kick_member(ctx, member: discord.Member, *, reason: Optional[str] = None):
    """Kick a member from the server"""
    kick_reason = reason or "No reason provided"
    await member.kick(reason=kick_reason)
    embed = discord.Embed(title="👢 Member Kicked", color=0xff6b6b)
    embed.add_field(name="User", value=f"{member.display_name} ({member})", inline=True)
    embed.add_field(name="Reason", value=kick_reason, inline=False)
    embed.add_field(name="Kicked by", value=ctx.author.display_name, inline=True)
    await ctx.send(embed=embed)

@bot.command(name='ban')
@commands.has_permissions(ban_members=True)
async def ban_member(ctx, member: discord.Member, *, reason: Optional[str] = None):
    """Ban a member from the server"""
    ban_reason = reason or "No reason provided"
    await member.ban(reason=ban_reason)
    embed = discord.Embed(title="🔨 Member Banned", color=0xff0000)
    embed.add_field(name="User", value=f"{member.display_name} ({member})", inline=True)
    embed.add_field(name="Reason", value=ban_reason, inline=False)
    embed.add_field(name="Banned by", value=ctx.author.display_name, inline=True)
    await ctx.send(embed=embed)

# Utility functions
async def update_game_stats(user_id, won, amount):
    """Update user's game statistics"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    if won:
        c.execute('UPDATE users SET total_winnings = total_winnings + ?, games_played = games_played + 1 WHERE user_id = ?', 
                 (amount, user_id))
    else:
        c.execute('UPDATE users SET total_losses = total_losses + ?, games_played = games_played + 1 WHERE user_id = ?', 
                 (amount, user_id))
    conn.commit()
    conn.close()
    
    # Check for VIP upgrade
    new_vip = await check_vip_upgrade(user_id)
    if new_vip:
        return new_vip
    return None

# Leaderboard
@bot.command(name='leaderboard', aliases=['lb', 'top'])
@commands.cooldown(1, 5, commands.BucketType.user)
async def leaderboard(ctx):
    """Show the top rupiah holders"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('SELECT user_id, rupiah, vip_level FROM users ORDER BY rupiah DESC LIMIT 10')
    results = c.fetchall()
    conn.close()
    
    if not results:
        await ctx.send("❌ No users found!")
        return
    
    embed = discord.Embed(title="🏆 Rupiah Leaderboard", color=0xffd700)
    
    medals = ["🥇", "🥈", "🥉"] + ["🏅"] * 7
    leaderboard_text = ""
    
    for i, (user_id, rupiah, vip_level) in enumerate(results):
        try:
            user = bot.get_user(user_id) or await bot.fetch_user(user_id)
            username = user.display_name if user else f"User#{user_id}"
        except:
            username = f"Unknown User"
        
        vip_emojis = ["", "🥉", "🥈", "🥇", "💎", "👑"]
        vip_emoji = vip_emojis[min(vip_level, 5)]
        
        leaderboard_text += f"{medals[i]} **{username}** {vip_emoji}\n💵 {rupiah:,} Rp\n\n"
    
    embed.description = leaderboard_text
    await ctx.send(embed=embed)

# Minigames for Earning Rupiah
@bot.command(name='trivia')
@commands.cooldown(1, 5, commands.BucketType.user)
async def trivia_game(ctx):
    """Answer trivia questions to earn rupiah!"""
    questions = [
        {"question": "What is the capital of Indonesia?", "options": ["A) Jakarta", "B) Surabaya", "C) Bandung", "D) Medan"], "answer": "A", "reward": 500},
        {"question": "Which planet is known as the Red Planet?", "options": ["A) Venus", "B) Mars", "C) Jupiter", "D) Saturn"], "answer": "B", "reward": 400},
        {"question": "What is 25 x 16?", "options": ["A) 400", "B) 410", "C) 390", "D) 420"], "answer": "A", "reward": 600},
        {"question": "Which programming language is known for web development?", "options": ["A) Python", "B) JavaScript", "C) C++", "D) Java"], "answer": "B", "reward": 450},
        {"question": "What year did Indonesia declare independence?", "options": ["A) 1945", "B) 1944", "C) 1946", "D) 1947"], "answer": "A", "reward": 550},
        {"question": "Who painted the Mona Lisa?", "options": ["A) Van Gogh", "B) Da Vinci", "C) Picasso", "D) Monet"], "answer": "B", "reward": 400},
        {"question": "What is the largest ocean on Earth?", "options": ["A) Atlantic", "B) Indian", "C) Arctic", "D) Pacific"], "answer": "D", "reward": 350},
        {"question": "Which element has the symbol 'Au'?", "options": ["A) Silver", "B) Gold", "C) Copper", "D) Iron"], "answer": "B", "reward": 500},
        {"question": "What is the speed of light?", "options": ["A) 300,000 km/s", "B) 150,000 km/s", "C) 299,792,458 m/s", "D) 250,000 km/s"], "answer": "C", "reward": 750},
        {"question": "Which country has the most time zones?", "options": ["A) Russia", "B) USA", "C) China", "D) Canada"], "answer": "A", "reward": 600},
        {"question": "What is the smallest prime number?", "options": ["A) 0", "B) 1", "C) 2", "D) 3"], "answer": "C", "reward": 400},
        {"question": "Who invented the telephone?", "options": ["A) Edison", "B) Bell", "C) Tesla", "D) Marconi"], "answer": "B", "reward": 450},
        {"question": "What is the currency of Japan?", "options": ["A) Yuan", "B) Won", "C) Yen", "D) Ringgit"], "answer": "C", "reward": 300},
        {"question": "Which gas makes up most of Earth's atmosphere?", "options": ["A) Oxygen", "B) Carbon Dioxide", "C) Nitrogen", "D) Hydrogen"], "answer": "C", "reward": 500},
        {"question": "What is 144 ÷ 12?", "options": ["A) 12", "B) 10", "C) 14", "D) 11"], "answer": "A", "reward": 350},
        {"question": "Which planet is closest to the Sun?", "options": ["A) Venus", "B) Mercury", "C) Earth", "D) Mars"], "answer": "B", "reward": 400},
        {"question": "Who wrote Romeo and Juliet?", "options": ["A) Dickens", "B) Shakespeare", "C) Austen", "D) Wilde"], "answer": "B", "reward": 450},
        {"question": "What is the hardest natural substance?", "options": ["A) Iron", "B) Quartz", "C) Diamond", "D) Gold"], "answer": "C", "reward": 500},
        {"question": "Which Indonesian island is known as 'Island of Gods'?", "options": ["A) Java", "B) Bali", "C) Sumatra", "D) Lombok"], "answer": "B", "reward": 600},
        {"question": "What does 'www' stand for?", "options": ["A) World Wide Web", "B) World Wide Wait", "C) World Web Wide", "D) Wide World Web"], "answer": "A", "reward": 350}
    ]
    
    question = random.choice(questions)
    
    embed = discord.Embed(title="🧠 Trivia Challenge!", color=0x4ecdc4)
    embed.add_field(name="Question", value=question["question"], inline=False)
    
    options_text = "\n".join(question["options"])
    embed.add_field(name="Options", value=options_text, inline=False)
    embed.add_field(name="Reward", value=f"💵 {question['reward']} Rp", inline=True)
    embed.set_footer(text="React with 🇦 🇧 🇨 🇩 to answer!")
    
    message = await ctx.send(embed=embed)
    reactions = ["🇦", "🇧", "🇨", "🇩"]
    for reaction in reactions:
        await message.add_reaction(reaction)
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in reactions and reaction.message.id == message.id
    
    try:
        reaction, user = await bot.wait_for('reaction_add', timeout=30.0, check=check)
        user_answer = {"🇦": "A", "🇧": "B", "🇨": "C", "🇩": "D"}[str(reaction.emoji)]
        
        if user_answer == question["answer"]:
            await update_rupiah(ctx.author.id, question["reward"])
            result_embed = discord.Embed(title="🎉 Correct!", color=0x4ecdc4)
            result_embed.add_field(name="Reward", value=f"💵 +{question['reward']} Rp", inline=True)
        else:
            result_embed = discord.Embed(title="❌ Wrong Answer!", color=0xff6b6b)
            result_embed.add_field(name="Correct Answer", value=question["answer"], inline=True)
            # Increased consolation prize
            consolation = 100
            await update_rupiah(ctx.author.id, consolation)
            result_embed.add_field(name="Consolation Prize", value=f"💵 +{consolation} Rp", inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="⏰ Time's Up!", color=0xff6b6b)
        timeout_embed.add_field(name="Correct Answer", value=question["answer"], inline=True)
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()

@bot.command(name='guess')
@commands.cooldown(1, 5, commands.BucketType.user)
async def number_guess(ctx):
    """Guess a number between 1-100 to win rupiah!"""
    target = random.randint(1, 100)
    max_attempts = 6
    attempts = 0
    base_reward = 800
    
    embed = discord.Embed(title="🎯 Number Guessing Game!", color=0xffd93d)
    embed.add_field(name="Challenge", value="I'm thinking of a number between 1-100", inline=False)
    embed.add_field(name="Max Attempts", value=f"{max_attempts} guesses", inline=True)
    embed.add_field(name="Max Reward", value=f"💵 {base_reward} Rp", inline=True)
    embed.set_footer(text="Type your guess!")
    
    await ctx.send(embed=embed)
    
    def check(message):
        return message.author == ctx.author and message.channel == ctx.channel
    
    while attempts < max_attempts:
        try:
            msg = await bot.wait_for('message', timeout=60.0, check=check)
            try:
                guess = int(msg.content)
                attempts += 1
                
                if guess == target:
                    reward = base_reward - (attempts - 1) * 100
                    await update_rupiah(ctx.author.id, reward)
                    win_embed = discord.Embed(title="🎉 Correct!", color=0x4ecdc4)
                    win_embed.add_field(name="Number", value=str(target), inline=True)
                    win_embed.add_field(name="Attempts", value=f"{attempts}/{max_attempts}", inline=True)
                    win_embed.add_field(name="Reward", value=f"💵 +{reward} Rp", inline=True)
                    await ctx.send(embed=win_embed)
                    return
                elif guess < target:
                    hint = f"📈 Too low! ({attempts}/{max_attempts})"
                elif guess > target:
                    hint = f"📉 Too high! ({attempts}/{max_attempts})"
                
                await ctx.send(hint)
                
            except ValueError:
                await ctx.send("❌ Please enter a valid number!")
                
        except asyncio.TimeoutError:
            timeout_embed = discord.Embed(title="⏰ Time's Up!", color=0xff6b6b)
            timeout_embed.add_field(name="The Number Was", value=str(target), inline=True)
            await ctx.send(embed=timeout_embed)
            return
    
    # Game over - max attempts reached
    lose_embed = discord.Embed(title="🎯 Game Over!", color=0xff6b6b)
    lose_embed.add_field(name="The Number Was", value=str(target), inline=True)
    # Increased consolation prize for trying
    consolation = 150
    await update_rupiah(ctx.author.id, consolation)
    lose_embed.add_field(name="Consolation Prize", value=f"💵 +{consolation} Rp", inline=True)
    await ctx.send(embed=lose_embed)

@bot.command(name='rps')
@commands.cooldown(1, 3, commands.BucketType.user)
async def rock_paper_scissors(ctx):
    """Play Rock Paper Scissors against the bot!"""
    choices = ["🪨", "📄", "✂️"]
    choice_names = {"🪨": "Rock", "📄": "Paper", "✂️": "Scissors"}
    
    embed = discord.Embed(title="🪨📄✂️ Rock Paper Scissors!", color=0xffd93d)
    embed.add_field(name="Choose Your Move", value="React with your choice!", inline=False)
    embed.add_field(name="Rewards", value="Win: 400 Rp\nTie: 150 Rp\nLose: 75 Rp", inline=True)
    embed.set_footer(text="React with 🪨 📄 or ✂️")
    
    message = await ctx.send(embed=embed)
    for choice in choices:
        await message.add_reaction(choice)
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in choices and reaction.message.id == message.id
    
    try:
        reaction, user = await bot.wait_for('reaction_add', timeout=20.0, check=check)
        user_choice = str(reaction.emoji)
        bot_choice = random.choice(choices)
        
        result_embed = discord.Embed(title="🪨📄✂️ Results!", color=0x2f3136)
        result_embed.add_field(name="Your Choice", value=f"{user_choice} {choice_names[user_choice]}", inline=True)
        result_embed.add_field(name="Bot Choice", value=f"{bot_choice} {choice_names[bot_choice]}", inline=True)
        
        # Determine winner
        if user_choice == bot_choice:
            result_embed.add_field(name="🤝 Result", value="It's a tie!", inline=False)
            reward = 150
            result_embed.color = 0xffd93d
        elif (user_choice == "🪨" and bot_choice == "✂️") or \
             (user_choice == "📄" and bot_choice == "🪨") or \
             (user_choice == "✂️" and bot_choice == "📄"):
            result_embed.add_field(name="🎉 Result", value="You win!", inline=False)
            reward = 400
            result_embed.color = 0x4ecdc4
        else:
            result_embed.add_field(name="💸 Result", value="You lose!", inline=False)
            reward = 75
            result_embed.color = 0xff6b6b
        
        await update_rupiah(ctx.author.id, reward)
        result_embed.add_field(name="Reward", value=f"💵 +{reward} Rp", inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="⏰ Too Slow!", color=0xff6b6b)
        timeout_embed.description = "You took too long to choose!"
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()

@bot.command(name='reaction')
@commands.cooldown(1, 4, commands.BucketType.user)
async def reaction_game(ctx):
    """Test your reaction time!"""
    embed = discord.Embed(title="⚡ Reaction Time Challenge!", color=0xffd93d)
    embed.add_field(name="Get Ready...", value="Wait for the 🎯 emoji to appear!", inline=False)
    embed.add_field(name="Reward", value="Up to 200 Rp based on speed!", inline=True)
    embed.set_footer(text="Click the 🎯 as fast as you can when it appears!")
    
    message = await ctx.send(embed=embed)
    
    # Random delay between 2-6 seconds
    delay = random.uniform(2, 6)
    await asyncio.sleep(delay)
    
    # Show the target
    start_time = asyncio.get_event_loop().time()
    target_embed = discord.Embed(title="🎯 NOW! CLICK THE TARGET!", color=0xff0000)
    await message.edit(embed=target_embed)
    await message.add_reaction("🎯")
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) == "🎯" and reaction.message.id == message.id
    
    try:
        reaction, user = await bot.wait_for('reaction_add', timeout=5.0, check=check)
        end_time = asyncio.get_event_loop().time()
        reaction_time = end_time - start_time
        
        # Calculate reward based on reaction time - increased rewards
        if reaction_time <= 0.5:
            reward = 600
            grade = "⚡ LIGHTNING FAST!"
            color = 0x4ecdc4
        elif reaction_time <= 1.0:
            reward = 450
            grade = "🔥 Very Fast!"
            color = 0x4ecdc4
        elif reaction_time <= 1.5:
            reward = 300
            grade = "👍 Good!"
            color = 0xffd93d
        elif reaction_time <= 2.5:
            reward = 200
            grade = "🐌 A bit slow..."
            color = 0xff6b6b
        else:
            reward = 100
            grade = "🦥 Very slow!"
            color = 0xff6b6b
        
        await update_rupiah(ctx.author.id, reward)
        
        result_embed = discord.Embed(title="⏱️ Reaction Results!", color=color)
        result_embed.add_field(name="Your Time", value=f"{reaction_time:.3f} seconds", inline=True)
        result_embed.add_field(name="Grade", value=grade, inline=True)
        result_embed.add_field(name="Reward", value=f"💵 +{reward} Rp", inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="😴 Too Slow!", color=0xff6b6b)
        timeout_embed.description = "You took more than 5 seconds!"
        # Increased consolation prize
        consolation = 75
        await update_rupiah(ctx.author.id, consolation)
        timeout_embed.add_field(name="Consolation Prize", value=f"💵 +{consolation} Rp", inline=True)
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()

# Rob Feature
@bot.command(name='rob')
@commands.cooldown(1, 300, commands.BucketType.user)  # 5 minute cooldown
async def rob_user(ctx, target: discord.Member):
    """Attempt to rob another user's rupiah!"""
    if target.id == ctx.author.id:
        await ctx.send("❌ You can't rob yourself!")
        return
    
    if target.bot:
        await ctx.send("❌ You can't rob bots!")
        return
    
    robber_data = await get_user_data(ctx.author.id)
    target_data = await get_user_data(target.id)
    
    robber_rupiah = robber_data[1]
    target_rupiah = target_data[1]
    target_vip = target_data[6]
    
    # Minimum rupiah requirement
    if robber_rupiah < 1000:
        await ctx.send("❌ You need at least 1,000 Rp to attempt a robbery!")
        return
    
    if target_rupiah < 500:
        await ctx.send(f"❌ {target.display_name} doesn't have enough rupiah to rob!")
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
    max_success_rate = 70
    min_success_rate = 30
    wealth_factor = min(target_rupiah / 10000, 1.0)  # More rupiah = lower success rate
    success_rate = max_success_rate - (wealth_factor * (max_success_rate - min_success_rate))
    
    rob_success = random.random() * 100 < success_rate
    
    embed = discord.Embed(title="🧑‍🦯 Robbery Attempt!", color=0x2f3136)
    embed.add_field(name="Robber", value=ctx.author.display_name, inline=True)
    embed.add_field(name="Target", value=target.display_name, inline=True)
    
    if rob_success:
        # Successful robbery
        max_steal = min(target_rupiah * 0.15, 2000)  # Max 15% or 2000 Rp
        stolen_amount = random.randint(int(max_steal * 0.5), int(max_steal))
        
        await update_rupiah(ctx.author.id, stolen_amount)
        await update_rupiah(target.id, -stolen_amount)
        
        embed.add_field(name="🎉 Success!", value=f"Stole {stolen_amount:,} Rp!", inline=False)
        embed.color = 0x4ecdc4
        
        # Notify target via DM (if possible)
        try:
            target_dm = discord.Embed(title="🚨 You've Been Robbed!", color=0xff6b6b)
            target_dm.add_field(name="Robber", value=ctx.author.display_name, inline=True)
            target_dm.add_field(name="Stolen", value=f"{stolen_amount:,} Rp", inline=True)
            target_dm.add_field(name="Server", value=ctx.guild.name, inline=True)
            await target.send(embed=target_dm)
        except:
            pass  # Ignore if DMs are disabled
        
    else:
        # Failed robbery
        penalty = random.randint(200, 500)
        await update_rupiah(ctx.author.id, -penalty)
        
        embed.add_field(name="❌ Failed!", value=f"Caught! Penalty: -{penalty:,} Rp", inline=False)
        embed.color = 0xff6b6b
    
    await ctx.send(embed=embed)

# Commands List
@bot.command(name='commands', aliases=['cmd'])
@commands.cooldown(1, 3, commands.BucketType.user)
async def help_command(ctx):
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

# Error handling
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        embed = discord.Embed(title="⏰ Cooldown Active!", color=0xff6b6b)
        embed.add_field(name="Wait Time", value=f"{error.retry_after:.1f} seconds", inline=True)
        embed.add_field(name="Reason", value="Prevents command spam", inline=True)
        embed.set_footer(text="Please wait before using this command again")
        await ctx.send(embed=embed, delete_after=5)  # Auto-delete after 5 seconds
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command!")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ Member not found!")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Invalid argument! Please check your command.")
    elif isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    else:
        print(f"Error: {error}")
        await ctx.send("❌ An error occurred while processing your command!")

# Initialize database and start bot
if __name__ == "__main__":
    import os
    init_database()
    print("Starting Rupiah Casino Bot...")
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ ERROR: DISCORD_BOT_TOKEN environment variable not set!")
        print("Please set your Discord bot token as an environment variable.")
        exit(1)
    bot.run(token)