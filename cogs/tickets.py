import discord
from discord.ext import commands
from discord import app_commands
import datetime
import io

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Closing ticket in 5 seconds... Generating transcript...", ephemeral=True)
        
        # Generate Transcript
        messages = [message async for message in interaction.channel.history(limit=500, oldest_first=True)]
        transcript = io.StringIO()
        for msg in messages:
            transcript.write(f"[{msg.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {msg.author}: {msg.content}\n")
        
        transcript_file = discord.File(io.BytesIO(transcript.getvalue().encode()), filename=f"transcript-{interaction.channel.name}.txt")
        
        # Log to mod-logs
        log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
        if log_channel:
            embed = discord.Embed(title="Ticket Closed", description=f"Ticket closed by {interaction.user.mention}", color=discord.Color.red())
            embed.add_field(name="Ticket", value=interaction.channel.name)
            await log_channel.send(embed=embed, file=transcript_file)

        await discord.utils.sleep_until(discord.utils.utcnow() + datetime.timedelta(seconds=5))
        await interaction.channel.delete()

    @discord.ui.button(label="Escalate to Urgent", style=discord.ButtonStyle.blurple, custom_id="urgent_ticket")
    async def urgent_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Ticket escalated! Pinging Support...", ephemeral=True)
        # Ping support role or admins
        support_role = discord.utils.get(interaction.guild.roles, name="Support")
        if support_role:
             await interaction.channel.send(f"{support_role.mention} This ticket has been marked as URGENT!")
        else:
             await interaction.channel.send("@here This ticket has been marked as URGENT!")

class TicketSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ticket", description="Open a support ticket")
    async def ticket_slash(self, interaction: discord.Interaction):
        await self.create_ticket(interaction)

    @commands.command(name="ticket")
    async def ticket_text(self, ctx):
        # Create a fake interaction-like object or just call a shared helper
        # For simplicity, we'll rewrite the helper availability
        await self.create_ticket(ctx)

    async def create_ticket(self, ctx_or_interaction):
        # Determine if it's an interaction or context
        is_interaction = isinstance(ctx_or_interaction, discord.Interaction)
        user = ctx_or_interaction.user if is_interaction else ctx_or_interaction.author
        guild = ctx_or_interaction.guild

        if is_interaction:
            reply = ctx_or_interaction.response.send_message
        else:
            reply = ctx_or_interaction.send

        support_role = discord.utils.get(guild.roles, name="Support")
        
        if not support_role:
             # Try to find a role with administrator permissions if Support role doesn't exist
            support_role = discord.utils.get(guild.roles, permissions=discord.Permissions(administrator=True))
            if not support_role:
                 await reply("Setup Error: 'Support' role not found and no Admin role found. Please simply create a role named 'Support'.", ephemeral=True)
                 return

        # Create overwrites
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            support_role: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }

        channel = await guild.create_text_channel(
            name=f"ticket-{user.name}",
            overwrites=overwrites,
            reason=f"Ticket for {user}"
        )

        await reply(f"Ticket created: {channel.mention}", ephemeral=True)
        
        embed = discord.Embed(title="Support Ticket", description="Describe your issue here. Support will be with you shortly.", color=discord.Color.blue())
        await channel.send(content=f"{user.mention} {support_role.mention}", embed=embed, view=TicketView())

async def setup(bot):
    await bot.add_cog(TicketSystem(bot))
