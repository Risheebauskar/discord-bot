import discord
from discord.ext import commands

class FAQSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.faqs = {
            "ip": "The server IP is `play.example.com`.",
            "store": "You can donate at `store.example.com`.",
            "apply": "Apply for staff here: `discord.gg/example/apply`.",
            "rules": "Please read <#rules-channel-id> for the server rules.",
            "status": "Check server status at `status.example.com`."
        }
        self.auto_triggers = {
            "what is the ip": "ip",
            "server ip": "ip",
            "how to donate": "store",
            "where to buy": "store",
            "how to apply": "apply",
            "staff application": "apply"
        }

    @commands.command(name="faq")
    async def faq(self, ctx, topic: str = None):
        if not topic:
            topics = ", ".join(self.faqs.keys())
            embed = discord.Embed(title="FAQ Topics", description=f"Available topics: `{topics}`\nUsage: `!faq <topic>`", color=discord.Color.gold())
            await ctx.send(embed=embed)
            return

        topic = topic.lower()
        if topic in self.faqs:
            embed = discord.Embed(title=f"FAQ: {topic.upper()}", description=self.faqs[topic], color=discord.Color.green())
            await ctx.send(embed=embed)
        else:
            await ctx.send(f"Topic not found. Available topics: {', '.join(self.faqs.keys())}")

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        content = message.content.lower()
        for trigger, topic in self.auto_triggers.items():
            if trigger in content:
                # To prevent spam, maybe checking a cooldown here would be good, but keeping it simple for now
                embed = discord.Embed(title="Auto-Help", description=self.faqs[topic], color=discord.Color.blue())
                embed.set_footer(text="I detected a question! (This is an automated response)")
                await message.channel.send(embed=embed, reference=message)
                break

async def setup(bot):
    await bot.add_cog(FAQSystem(bot))
