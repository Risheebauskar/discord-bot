import discord
from discord.ext import commands

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.banned_words = ["badword1", "badword2", "scam", "phishing"]  # Replace with actual bad words

    @commands.command(name="report")
    async def report(self, ctx, member: discord.Member, *, reason: str):
        # Notify user report was received
        await ctx.message.delete()
        await ctx.send(f"Report received against {member.mention}. Thank you.", delete_after=5)

        # Log to mod-logs
        log_channel = discord.utils.get(ctx.guild.text_channels, name="mod-logs")
        if log_channel:
            embed = discord.Embed(title="User Report", color=discord.Color.red())
            embed.add_field(name="User", value=member.mention, inline=False)
            embed.add_field(name="Reported By", value=ctx.author.mention, inline=False)
            embed.add_field(name="Reason", value=reason, inline=False)
            embed.timestamp = ctx.message.created_at
            await log_channel.send(embed=embed)
        else:
            await ctx.send("Error: #mod-logs channel not found.", delete_after=5)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        content = message.content.lower()
        if any(word in content for word in self.banned_words):
            await message.delete()
            await message.channel.send(f"{message.author.mention}, that language is not allowed here.", delete_after=5)
            
            # Log violation
            log_channel = discord.utils.get(message.guild.text_channels, name="mod-logs")
            if log_channel:
                embed = discord.Embed(title="Auto-Mod Violation", color=discord.Color.orange())
                embed.add_field(name="User", value=message.author.mention, inline=False)
                embed.add_field(name="Content", value=message.content, inline=False)
                embed.timestamp = message.created_at
                await log_channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Moderation(bot))
