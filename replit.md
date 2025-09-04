# Discord Gambling Bot - Rupiah Casino

## Overview
A comprehensive Discord gambling bot featuring a robust rupiah currency system with multiple gambling games, VIP system, and loan functionality.

## Recent Changes (September 04, 2025)
- Set up complete gambling bot with Discord.py
- Implemented secure rupiah currency system with transaction validation
- Added administrator commands (kick, ban) with proper permissions
- Created blackjack game with full card logic and betting
- Built horse racing simulator with realistic odds
- Implemented VIP system with progressive benefits
- Added loan system with interest rates based on VIP level
- Created daily reward system with VIP bonuses
- Added basic gambling games (coin flip)
- Configured bot workflow for deployment

## Features
### Currency System
- **Rupiah Currency**: Robust currency with validation and error prevention
- **Daily Rewards**: 500 base + VIP bonus + streak multiplier
- **Daily Streaks**: Up to 3x multiplier for consecutive logins
- **Transaction Safety**: Atomic operations with rollback protection
- **Balance Validation**: Prevents negative balances and overflow

### Gambling Games
- **Blackjack**: Full card game with dealer AI, emoji reactions
- **Horse Racing**: 6 horses with different odds, animated race progress
- **Coin Flip**: Simple heads/tails betting with house edge
- **Slots**: 3-reel slot machine with multiple symbols

### Minigames (Skill-Based)
- **Trivia**: Answer questions to earn rupiah (up to 750 Rp)
- **Number Guessing**: Guess the number for rewards (up to 800 Rp)
- **Rock Paper Scissors**: Beat the bot (up to 400 Rp)
- **Reaction Test**: Fast clicking challenge (up to 600 Rp)

### PvP Features
- **Rob System**: Steal rupiah from other users (5min cooldown)
- **VIP Protection**: Level 3+ VIP users immune to robbery
- **Risk/Reward**: Failed robbery attempts have penalties

### VIP System
- **6 Levels**: Regular → Bronze → Silver → Gold → Diamond → Royal
- **Progressive Benefits**: Higher daily rewards, betting limits, loan access
- **Automatic Upgrades**: Based on total winnings thresholds

### Loan System
- **VIP Required**: Bronze level minimum for loan access
- **Interest Rates**: 8-20% based on VIP level (7-day terms)
- **Loan Limits**: 5,000 - 1,000,000 rupiah based on VIP level
- **Repayment Tracking**: Full or partial repayments supported

### Administrative Features
- **Moderation**: Kick and ban commands with reason logging
- **Economy Management**: Admin commands to give/take/set rupiah
- **User Management**: Complete user data and statistics tracking

## Bot Commands
### Currency
- `!balance` - Check rupiah balance and VIP status
- `!daily` - Claim daily rupiah reward
- `!leaderboard` - Show top rupiah holders

### Gambling
- `!coinflip <bet> <heads/tails>` - Bet on coin flip
- `!blackjack <bet>` - Start blackjack game (use emoji reactions 🃏/✋)
- `!slots <bet>` - Play the slot machine with 3 reels
- `!horserace <bet> <horse 1-6>` - Bet on horse racing

### Minigames (Earn Rupiah)
- `!trivia` - Answer trivia questions (up to 750 Rp)
- `!guess` - Number guessing game (up to 800 Rp)
- `!rps` - Rock Paper Scissors against bot (up to 400 Rp)
- `!reaction` - Reaction time challenge (up to 600 Rp)

### PvP Commands
- `!rob <user>` - Attempt to steal rupiah from another user

### VIP & Loans
- `!vip` - Check VIP status and benefits
- `!loan <amount>` - Request loan (VIP required)
- `!repay [amount]` - Repay loan (full if no amount)

### Admin Only
- `!give <user> <amount>` - Give rupiah to user
- `!take <user> <amount>` - Remove rupiah from user
- `!setbalance <user> <amount>` - Set user's balance
- `!kick <user> [reason]` - Kick member
- `!ban <user> [reason]` - Ban member

## Project Architecture
- **Database**: SQLite with users and loans tables
- **Framework**: Discord.py with command extensions
- **Security**: Proper permission checks and input validation
- **Error Handling**: Comprehensive error management
- **Data Integrity**: Transaction safety and balance validation

## Configuration
- **Bot Token**: Set via DISCORD_BOT_TOKEN environment variable
- **Permissions**: Requires message content, member intents
- **Database**: Auto-initializes gambling_bot.db on startup