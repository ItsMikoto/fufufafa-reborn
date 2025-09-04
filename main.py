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
async def daily_reward(ctx):
    """Claim your daily rupiah reward"""
    user_data = await get_user_data(ctx.author.id)
    last_claim = user_data[2]
    
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    
    if last_claim == today:
        embed = discord.Embed(title="⏰ Already Claimed!", 
                            description="You've already claimed your daily reward today!", 
                            color=0xff6b6b)
        await ctx.send(embed=embed)
        return
    
    # Calculate daily reward based on VIP level
    base_reward = 500
    vip_level = user_data[6]
    vip_bonus = vip_level * 100
    total_reward = base_reward + vip_bonus
    
    await update_rupiah(ctx.author.id, total_reward)
    
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET daily_last_claim = ? WHERE user_id = ?', (today, str(ctx.author.id)))
    conn.commit()
    conn.close()
    
    embed = discord.Embed(title="🎁 Daily Reward Claimed!", color=0x4ecdc4)
    embed.add_field(name="Reward", value=f"💵 {total_reward:,} Rp", inline=False)
    if vip_bonus > 0:
        embed.add_field(name="VIP Bonus", value=f"✨ +{vip_bonus:,} Rp", inline=True)
    embed.set_footer(text="Come back tomorrow for another reward!")
    
    await ctx.send(embed=embed)

# Basic Gambling Commands
@bot.command(name='coinflip', aliases=['cf'])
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
    
    embed.set_footer(text="Use !hit to draw a card or !stand to end your turn")
    await ctx.send(embed=embed)

@bot.command(name='hit')
async def blackjack_hit(ctx):
    """Draw another card in blackjack"""
    if ctx.author.id not in active_blackjack_games:
        await ctx.send("❌ You don't have an active blackjack game!")
        return
    
    game = active_blackjack_games[ctx.author.id]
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
        await ctx.send(embed=embed)
        await handle_blackjack_end(ctx, "bust")
    elif player_value == 21:
        embed.set_footer(text="🎯 Perfect 21!")
        await ctx.send(embed=embed)
        await handle_blackjack_end(ctx, "21")
    else:
        embed.set_footer(text="Use !hit to draw another card or !stand to end your turn")
        await ctx.send(embed=embed)

@bot.command(name='stand')
async def blackjack_stand(ctx):
    """End your turn in blackjack"""
    if ctx.author.id not in active_blackjack_games:
        await ctx.send("❌ You don't have an active blackjack game!")
        return
    
    await handle_blackjack_end(ctx, "stand")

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

# Horse Racing
@bot.command(name='horserace', aliases=['hr'])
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
    
    # Horse names and emojis
    horses = [
        ("🐎 Thunder", 2.1),
        ("🏇 Lightning", 3.2),
        ("🐴 Storm", 4.5),
        ("🦄 Magic", 6.0),
        ("🐎 Blaze", 2.8),
        ("🏇 Spirit", 5.2)
    ]
    
    embed = discord.Embed(title="🏁 Horse Race Starting!", color=0xffd93d)
    embed.description = "The race is about to begin!"
    
    race_field = ""
    for i, (name, odds) in enumerate(horses, 1):
        marker = "👑" if i == horse else "🔸"
        race_field += f"{marker} Horse {i}: {name} (Odds: {odds}:1)\n"
    
    embed.add_field(name="🐎 Horses", value=race_field, inline=False)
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
    
    # Determine winner
    winner = random.choices(list(range(1, 7)), weights=[0.2, 0.15, 0.12, 0.08, 0.18, 0.10])[0]
    winner_name, odds = horses[winner - 1]
    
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

# Error handling
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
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