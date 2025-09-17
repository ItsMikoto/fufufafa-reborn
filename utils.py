import discord
import random
from typing import List, Tuple

def get_vip_info(vip_level: int) -> Tuple[str, str]:
    """Get VIP emoji and name for a given level"""
    vip_emojis = ["", "🥉", "🥈", "🥇", "💎", "👑"]
    vip_names = ["Regular", "Bronze", "Silver", "Gold", "Diamond", "Royal"]
    
    level = min(vip_level, 5)
    return vip_emojis[level], vip_names[level]

def get_vip_thresholds() -> List[int]:
    """Get VIP level thresholds"""
    return [0, 10000, 50000, 200000, 1000000, 5000000]

def get_vip_loan_limits() -> List[int]:
    """Get maximum loan amounts by VIP level"""
    return [0, 5000, 15000, 50000, 200000, 1000000]

def get_vip_interest_rates() -> List[float]:
    """Get interest rates by VIP level (lower VIP = higher interest)"""
    return [0.0, 0.20, 0.15, 0.12, 0.10, 0.08]

def create_error_embed(title: str, message: str) -> discord.Embed:
    """Create a red error embed"""
    embed = discord.Embed(title=title, description=message, color=0xff6b6b)
    return embed

def create_success_embed(title: str, message: str = "") -> discord.Embed:
    """Create a green success embed"""
    embed = discord.Embed(title=title, color=0x4ecdc4)
    if message:
        embed.description = message
    return embed

def create_info_embed(title: str, message: str = "") -> discord.Embed:
    """Create a yellow info embed"""
    embed = discord.Embed(title=title, color=0xffd93d)
    if message:
        embed.description = message
    return embed

def format_rupiah(amount: int) -> str:
    """Format rupiah amount with comma separators"""
    return f"{amount:,} Rp"

def calculate_success_rate(target_rupiah: int, max_rate: int = 70, min_rate: int = 30) -> float:
    """Calculate robbery success rate based on target's wealth"""
    wealth_factor = min(target_rupiah / 10000, 1.0)
    return max_rate - (wealth_factor * (max_rate - min_rate))

def get_leaderboard_medals() -> List[str]:
    """Get medal emojis for leaderboard positions"""
    return ["🥇", "🥈", "🥉"] + ["🏅"] * 7

def shuffle_deck() -> List[Tuple[str, str]]:
    """Create and shuffle a deck of cards for blackjack"""
    suits = ['♠', '♥', '♦', '♣']
    ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K']
    deck = [(rank, suit) for suit in suits for rank in ranks]
    random.shuffle(deck)
    return deck