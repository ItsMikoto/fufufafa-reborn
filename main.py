import discord
from discord.ext import commands
import os
import asyncio

# Import database initialization
from database import init_database

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} has started and is ready for gambling!')
    await bot.change_presence(activity=discord.Game(name="🎰 Rupiah Casino"))

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.CommandOnCooldown):
        embed = discord.Embed(title="⏰ Cooldown Active!", color=0xff6b6b)
        embed.add_field(name="Wait Time", value=f"{error.retry_after:.1f} seconds", inline=True)
        embed.add_field(name="Reason", value="Prevents command spam", inline=True)
        embed.set_footer(text="Please wait before using this command again")
        await ctx.send(embed=embed, delete_after=5)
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

async def load_extensions():
    """Load all command modules"""
    extensions = [
        'commands.currency',
        'commands.gambling', 
        'commands.vip_loans',
        'commands.pvp',
        'commands.admin',
        'commands.help'
    ]
    
    for extension in extensions:
        try:
            await bot.load_extension(extension)
            print(f"✅ Loaded {extension}")
        except Exception as e:
            print(f"❌ Failed to load {extension}: {e}")

async def main():
    """Main bot startup function"""
    # Initialize database
    init_database()
    print("Database initialized")
    
    # Load all command extensions
    await load_extensions()
    
    # Get bot token
    token = os.getenv('DISCORD_BOT_TOKEN')
    if not token:
        print("❌ ERROR: DISCORD_BOT_TOKEN environment variable not set!")
        print("Please set your Discord bot token as an environment variable.")
        return
    
    print("Starting Rupiah Casino Bot...")
    await bot.start(token)

if __name__ == "__main__":
    asyncio.run(main())