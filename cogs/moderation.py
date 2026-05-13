import discord
from discord.ext import commands
from discord import app_commands
import datetime

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.banned_words = ["badword1", "badword2", "scam", "phishing"]  # Replace with actual bad words

    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        try:
            await member.kick(reason=f"Kicked by {interaction.user}: {reason}")
            await interaction.response.send_message(f"Successfully kicked {member.display_name}. Reason: {reason}", ephemeral=True)
            
            log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
            if log_channel:
                embed = discord.Embed(title="Member Kicked", color=discord.Color.orange())
                embed.add_field(name="User", value=f"{member} ({member.id})")
                embed.add_field(name="Moderator", value=interaction.user.mention)
                embed.add_field(name="Reason", value=reason)
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to kick this member.", ephemeral=True)

    @app_commands.command(name="ban", description="Ban a member from the server")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        try:
            await member.ban(reason=f"Banned by {interaction.user}: {reason}")
            await interaction.response.send_message(f"Successfully banned {member.display_name}. Reason: {reason}", ephemeral=True)
            
            log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
            if log_channel:
                embed = discord.Embed(title="Member Banned", color=discord.Color.red())
                embed.add_field(name="User", value=f"{member} ({member.id})")
                embed.add_field(name="Moderator", value=interaction.user.mention)
                embed.add_field(name="Reason", value=reason)
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to ban this member.", ephemeral=True)

    @app_commands.command(name="timeout", description="Timeout a member for a specified duration (minutes)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout_slash(self, interaction: discord.Interaction, member: discord.Member, minutes: int, reason: str = "No reason provided"):
        try:
            duration = datetime.timedelta(minutes=minutes)
            await member.timeout(duration, reason=f"Timed out by {interaction.user}: {reason}")
            await interaction.response.send_message(f"Successfully timed out {member.display_name} for {minutes} minutes. Reason: {reason}", ephemeral=True)
            
            log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
            if log_channel:
                embed = discord.Embed(title="Member Timed Out", color=discord.Color.yellow())
                embed.add_field(name="User", value=f"{member} ({member.id})")
                embed.add_field(name="Moderator", value=interaction.user.mention)
                embed.add_field(name="Duration", value=f"{minutes} minutes")
                embed.add_field(name="Reason", value=reason)
                await log_channel.send(embed=embed)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to timeout this member.", ephemeral=True)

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
