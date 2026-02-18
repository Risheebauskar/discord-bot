import discord
from discord.ext import commands

class Feedback(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="suggest")
    async def suggest(self, ctx, *, suggestion: str):
        # Find suggestions channel
        channel = discord.utils.get(ctx.guild.text_channels, name="suggestions")
        if not channel:
            # Try to create it if it doesn't exist? For now, just error or notify admin.
            # Use fallback to current channel or error
            await ctx.send("Error: #suggestions channel not found. Please ask an admin to create it.")
            return

        embed = discord.Embed(title="New Suggestion", description=suggestion, color=discord.Color.purple())
        embed.set_author(name=ctx.author.display_name, icon_url=ctx.author.display_avatar.url)
        embed.timestamp = ctx.message.created_at
        
        msg = await channel.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")
        
        await ctx.message.delete()
        await ctx.send("Suggestion sent!", delete_after=5)

async def setup(bot):
    await bot.add_cog(Feedback(bot))
