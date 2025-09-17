import sqlite3
import datetime
from typing import Optional, Tuple, List, Any

def init_database():
    """Initialize the gambling bot database with users and loans tables"""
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

async def get_user_data(user_id: int) -> Tuple:
    """Get user data from database, create new user if doesn't exist"""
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

async def update_rupiah(user_id: int, amount: int):
    """Add or subtract rupiah from user's balance"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET rupiah = rupiah + ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

async def set_rupiah(user_id: int, amount: int):
    """Set user's rupiah balance to a specific amount"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET rupiah = ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

async def get_rupiah(user_id: int) -> int:
    """Get user's current rupiah balance"""
    user_data = await get_user_data(user_id)
    return user_data[1]

async def update_xp(user_id: int, xp_amount: int):
    """Update user XP (currently not stored in database, but function exists for future use)"""
    # This function exists for future XP implementation
    # For now it's a placeholder that does nothing
    pass

async def update_game_stats(user_id: int, won: bool, amount: int) -> Optional[int]:
    """Update game statistics for a user and check for VIP upgrades"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    if won:
        c.execute('UPDATE users SET total_winnings = total_winnings + ?, games_played = games_played + 1 WHERE user_id = ?', (amount, user_id))
    else:
        c.execute('UPDATE users SET total_losses = total_losses + ?, games_played = games_played + 1 WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()
    
    # Check for VIP upgrade
    new_vip = await check_vip_upgrade(user_id)
    if new_vip:
        return new_vip
    return None

async def check_vip_upgrade(user_id: int) -> Optional[int]:
    """Check if user should be upgraded to higher VIP level"""
    user_data = await get_user_data(user_id)
    total_winnings = user_data[4]
    current_vip = user_data[7]
    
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

async def update_daily_claim(user_id: int, today: str, new_streak: int):
    """Update user's daily claim date and streak"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET daily_last_claim = ?, daily_streak = ? WHERE user_id = ?', 
             (today, new_streak, user_id))
    conn.commit()
    conn.close()

async def get_leaderboard(limit: int = 10) -> List[Tuple]:
    """Get top users by rupiah balance"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('SELECT user_id, rupiah, vip_level FROM users ORDER BY rupiah DESC LIMIT ?', (limit,))
    results = c.fetchall()
    conn.close()
    return results

async def update_loan(user_id: int, amount: int, due_date: str):
    """Update user's active loan"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET loan_amount = ?, loan_due_date = ? WHERE user_id = ?', 
             (amount, due_date, user_id))
    conn.commit()
    conn.close()

async def add_loan_record(user_id: int, amount: int, interest_rate: float, due_date: str):
    """Add loan record to loans table"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('INSERT INTO loans (user_id, amount, interest_rate, due_date) VALUES (?, ?, ?, ?)',
             (user_id, amount, interest_rate, due_date))
    conn.commit()
    conn.close()

async def clear_loan(user_id: int):
    """Clear user's active loan"""
    conn = sqlite3.connect('gambling_bot.db')
    c = conn.cursor()
    c.execute('UPDATE users SET loan_amount = 0, loan_due_date = NULL WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()