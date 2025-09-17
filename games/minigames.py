import discord
from discord.ext import commands
import random
import asyncio

from database import get_rupiah, update_rupiah, update_xp
from utils import create_error_embed, create_success_embed, format_rupiah

async def coinflip_command(ctx, bet: int, choice: str = ""):
    """Bet rupiah on a coin flip (heads/tails)"""
    if bet <= 0:
        embed = create_error_embed("❌ Invalid Bet", "Bet amount must be positive!")
        await ctx.send(embed=embed)
        return
    
    if choice not in ['heads', 'tails', 'h', 't']:
        embed = create_error_embed("❌ Invalid Choice", "Choose 'heads' or 'tails' (or 'h'/'t')!")
        await ctx.send(embed=embed)
        return
    
    user_rupiah = await get_rupiah(ctx.author.id)
    if bet > user_rupiah:
        embed = create_error_embed("❌ Insufficient Funds", f"You don't have enough rupiah! Balance: {format_rupiah(user_rupiah)}")
        await ctx.send(embed=embed)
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
        profit = winnings - bet
        await update_rupiah(ctx.author.id, profit)
        embed.add_field(name="🎉 You Won!", value=f"💵 +{format_rupiah(winnings)}", inline=False)
        embed.color = 0x4ecdc4
    else:
        # Lose
        await update_rupiah(ctx.author.id, -bet)
        embed.add_field(name="💸 You Lost!", value=f"💵 -{format_rupiah(bet)}", inline=False)
        embed.color = 0xff6b6b
    
    await ctx.send(embed=embed)

async def trivia_command(ctx):
    """Answer trivia questions to earn rupiah!"""
    questions = [
        {"q": "What is the capital of Indonesia?", "options": ["🇮🇩 Jakarta", "🏙️ Bandung", "🌆 Surabaya", "🏘️ Medan"], "correct": 0},
        {"q": "Which planet is known as the Red Planet?", "options": ["🌍 Earth", "🪐 Mars", "🌕 Moon", "☄️ Venus"], "correct": 1},
        {"q": "What is 7 × 8?", "options": ["54", "56", "64", "48"], "correct": 1},
        {"q": "Who painted the Mona Lisa?", "options": ["🎨 Van Gogh", "🖼️ Picasso", "🎭 Da Vinci", "🖌️ Monet"], "correct": 2},
        {"q": "What is the largest ocean on Earth?", "options": ["🌊 Atlantic", "🏔️ Arctic", "🏝️ Indian", "🌺 Pacific"], "correct": 3},
        {"q": "How many continents are there?", "options": ["5", "6", "7", "8"], "correct": 2},
        {"q": "What gas do plants absorb from the atmosphere?", "options": ["🫁 Oxygen", "💨 Carbon Dioxide", "🌬️ Nitrogen", "💧 Hydrogen"], "correct": 1},
        {"q": "Which animal is known as the 'King of the Jungle'?", "options": ["🐅 Tiger", "🦁 Lion", "🐆 Leopard", "🐻 Bear"], "correct": 1}
    ]
    
    question_data = random.choice(questions)
    question = question_data["q"]
    options = question_data["options"]
    correct_answer = options[question_data["correct"]]
    
    # Rewards based on difficulty
    base_reward = random.randint(400, 750)
    xp_reward = random.randint(5, 15)
    
    embed = discord.Embed(title="🧠 Trivia Challenge!", color=0xffd93d)
    embed.add_field(name="Question", value=question, inline=False)
    
    options_text = ""
    reactions = ["1️⃣", "2️⃣", "3️⃣", "4️⃣"]
    for i, option in enumerate(options):
        options_text += f"{reactions[i]} {option}\n"
    
    embed.add_field(name="Options", value=options_text, inline=False)
    embed.add_field(name="Reward", value=f"Up to {format_rupiah(base_reward)} + {xp_reward} XP", inline=True)
    embed.set_footer(text="You have 30 seconds to answer!")
    
    message = await ctx.send(embed=embed)
    
    # Add reaction options
    for i in range(len(options)):
        await message.add_reaction(reactions[i])
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in reactions[:len(options)] and reaction.message.id == message.id
    
    try:
        reaction, user = await ctx.bot.wait_for('reaction_add', timeout=30.0, check=check)
        user_answer_index = reactions.index(str(reaction.emoji))
        user_answer = options[user_answer_index]
        
        if user_answer == correct_answer:
            await update_rupiah(ctx.author.id, base_reward)
            await update_xp(ctx.author.id, xp_reward)
            result_embed = discord.Embed(title="🎉 Correct!", color=0x4ecdc4)
            result_embed.add_field(name="Reward", value=f"💵 +{format_rupiah(base_reward)} | ⭐ +{xp_reward} XP", inline=True)
        else:
            consolation = 100
            await update_rupiah(ctx.author.id, consolation)
            await update_xp(ctx.author.id, 2)
            result_embed = discord.Embed(title="❌ Wrong Answer!", color=0xff6b6b)
            result_embed.add_field(name="Correct Answer", value=correct_answer, inline=True)
            result_embed.add_field(name="Consolation Prize", value=f"💵 +{format_rupiah(consolation)} | ⭐ +2 XP", inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="⏰ Time's Up!", color=0xff6b6b)
        timeout_embed.add_field(name="Correct Answer", value=correct_answer, inline=True)
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()

async def number_guess_command(ctx):
    """Guess a number between 1-100 to win rupiah!"""
    target = random.randint(1, 100)
    max_attempts = 6
    attempts = 0
    base_reward = 800
    
    embed = discord.Embed(title="🎯 Number Guessing Game!", color=0xffd93d)
    embed.add_field(name="Challenge", value="I'm thinking of a number between 1-100", inline=False)
    embed.add_field(name="Max Attempts", value=f"{max_attempts} guesses", inline=True)
    embed.add_field(name="Max Reward", value=format_rupiah(base_reward), inline=True)
    embed.set_footer(text="Type your guess!")
    
    await ctx.send(embed=embed)
    
    def check(message):
        return message.author == ctx.author and message.channel == ctx.channel
    
    while attempts < max_attempts:
        try:
            msg = await ctx.bot.wait_for('message', timeout=60.0, check=check)
            try:
                guess = int(msg.content)
                attempts += 1
                
                if guess == target:
                    reward = base_reward - (attempts - 1) * 100
                    await update_rupiah(ctx.author.id, reward)
                    win_embed = discord.Embed(title="🎉 Correct!", color=0x4ecdc4)
                    win_embed.add_field(name="Number", value=str(target), inline=True)
                    win_embed.add_field(name="Attempts", value=f"{attempts}/{max_attempts}", inline=True)
                    win_embed.add_field(name="Reward", value=f"💵 +{format_rupiah(reward)}", inline=True)
                    await ctx.send(embed=win_embed)
                    return
                elif guess < target:
                    hint = f"📈 Too low! ({attempts}/{max_attempts})"
                else:  # guess > target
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
    consolation = 150
    await update_rupiah(ctx.author.id, consolation)
    lose_embed.add_field(name="Consolation Prize", value=format_rupiah(consolation), inline=True)
    await ctx.send(embed=lose_embed)

async def rock_paper_scissors_command(ctx):
    """Play Rock Paper Scissors against the bot!"""
    choices = ["🪨", "📄", "✂️"]
    choice_names = {"🪨": "Rock", "📄": "Paper", "✂️": "Scissors"}
    
    embed = discord.Embed(title="🪨📄✂️ Rock Paper Scissors!", color=0xffd93d)
    embed.add_field(name="Choose Your Move", value="React with your choice!", inline=False)
    embed.add_field(name="Rewards", value=f"Win: {format_rupiah(400)}\nTie: {format_rupiah(150)}\nLose: {format_rupiah(75)}", inline=True)
    embed.set_footer(text="React with 🪨 📄 or ✂️")
    
    message = await ctx.send(embed=embed)
    for choice in choices:
        await message.add_reaction(choice)
    
    def check(reaction, user):
        return user == ctx.author and str(reaction.emoji) in choices and reaction.message.id == message.id
    
    try:
        reaction, user = await ctx.bot.wait_for('reaction_add', timeout=20.0, check=check)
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
        result_embed.add_field(name="Reward", value=format_rupiah(reward), inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="⏰ Too Slow!", color=0xff6b6b)
        timeout_embed.description = "You took too long to choose!"
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()

async def reaction_game_command(ctx):
    """Test your reaction time!"""
    embed = discord.Embed(title="⚡ Reaction Time Challenge!", color=0xffd93d)
    embed.add_field(name="Get Ready...", value="Wait for the 🎯 emoji to appear!", inline=False)
    embed.add_field(name="Reward", value=f"Up to {format_rupiah(600)} based on speed!", inline=True)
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
        reaction, user = await ctx.bot.wait_for('reaction_add', timeout=5.0, check=check)
        end_time = asyncio.get_event_loop().time()
        reaction_time = end_time - start_time
        
        # Calculate reward based on reaction time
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
        result_embed.add_field(name="Reward", value=format_rupiah(reward), inline=True)
        
        await message.edit(embed=result_embed)
        await message.clear_reactions()
        
    except asyncio.TimeoutError:
        timeout_embed = discord.Embed(title="😴 Too Slow!", color=0xff6b6b)
        timeout_embed.description = "You took more than 5 seconds!"
        consolation = 75
        await update_rupiah(ctx.author.id, consolation)
        timeout_embed.add_field(name="Consolation Prize", value=format_rupiah(consolation), inline=True)
        await message.edit(embed=timeout_embed)
        await message.clear_reactions()