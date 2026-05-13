import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')

class SupportBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix='!', intents=intents)

    async def setup_hook(self):
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                await self.load_extension(f'cogs.{filename[:-3]}')
        
        # Load persistent views
        from cogs.panel import SupportPanelView
        from cogs.tickets import TicketView
        self.add_view(SupportPanelView(self))
        self.add_view(TicketView())

        await self.tree.sync()
        print("Commands synced")

    async def on_ready(self):
        print(f'{self.user} is connected to Discord!')
        print(f'Connected to guilds: {[guild.name for guild in self.guilds]}')
        await self.change_presence(activity=discord.Game(name="!ticket | /ticket"))

    async def on_message(self, message):
        print(f'Message from {message.author}: {message.content}')
        await self.process_commands(message)

bot = SupportBot()

@bot.command()
async def sync(ctx):
    fmt = await ctx.bot.tree.sync(guild=ctx.guild)
    await ctx.send(f'Synced {len(fmt)} commands to the current guild.')
    # Also sync globally to be safe, but guild sync is instant
    await ctx.bot.tree.sync()

if __name__ == '__main__':
    if not TOKEN or TOKEN == "your_token_here":
        print("Error: DISCORD_TOKEN not found in .env file or is still the default value.")
    else:
        bot.run(TOKEN)
