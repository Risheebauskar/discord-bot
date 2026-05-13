import discord
from discord.ext import commands
from discord import app_commands
import datetime
import io
import json
import os

CONFIG_PATH = "data/config.json"

def load_config():
    default_config = {
        "support_role_id": None,
        "support_category_id": None,
        "report_category_id": None
    }
    if not os.path.exists(CONFIG_PATH):
        return default_config
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
        # Ensure all keys exist
        for key, value in default_config.items():
            if key not in config:
                config[key] = value
        return config

def save_config(config):
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)

class AddUserModal(discord.ui.Modal, title="Add User to Ticket"):
    user_id = discord.ui.TextInput(label="User ID", placeholder="Enter the ID of the user to add", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            user = interaction.guild.get_member(int(self.user_id.value))
            if not user:
                return await interaction.response.send_message("User not found in this server.", ephemeral=True)
            
            await interaction.channel.set_permissions(user, read_messages=True, send_messages=True)
            await interaction.response.send_message(f"Added {user.mention} to the ticket.", ephemeral=False)
        except ValueError:
            await interaction.response.send_message("Invalid User ID.", ephemeral=True)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Claim Ticket", style=discord.ButtonStyle.success, custom_id="claim_ticket", emoji="🙋‍♂️")
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check if user has support role or is admin
        config = load_config()
        support_role_id = config.get("support_role_id")
        is_support = False
        if support_role_id:
            role = interaction.guild.get_role(support_role_id)
            if role in interaction.user.roles:
                is_support = True
        
        if not is_support and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Only support staff can claim tickets.", ephemeral=True)

        await interaction.response.send_message(f"Ticket claimed by {interaction.user.mention}!", ephemeral=False)
        button.disabled = True
        button.label = f"Claimed by {interaction.user.display_name}"
        await interaction.message.edit(view=self)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket", emoji="🔒")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Check if user has support role or is admin
        config = load_config()
        support_role_id = config.get("support_role_id")
        is_support = False
        if support_role_id:
            role = interaction.guild.get_role(support_role_id)
            if role in interaction.user.roles:
                is_support = True
        
        if not is_support and not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Only support staff can close tickets.", ephemeral=True)

        await interaction.response.send_message("Closing ticket in 5 seconds... Generating transcript...", ephemeral=True)
        
        # Generate Transcript
        messages = [message async for message in interaction.channel.history(limit=500, oldest_first=True)]
        transcript = io.StringIO()
        transcript.write(f"--- Transcript for Ticket: {interaction.channel.name} ---\n")
        transcript.write(f"Closed by: {interaction.user} at {discord.utils.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n")
        
        for msg in messages:
            transcript.write(f"[{msg.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {msg.author}: {msg.content}\n")
            if msg.attachments:
                for attachment in msg.attachments:
                    transcript.write(f" (Attachment: {attachment.url})\n")
        
        transcript_bytes = transcript.getvalue().encode()
        transcript_file = discord.File(io.BytesIO(transcript_bytes), filename=f"transcript-{interaction.channel.name}.txt")
        
        # Identify ticket owner (from topic)
        owner = None
        if interaction.channel.topic:
            try:
                owner_id = int(interaction.channel.topic.strip())
                owner = interaction.guild.get_member(owner_id)
            except ValueError:
                pass
        
        # Send DM to owner
        if owner:
            try:
                dm_embed = discord.Embed(
                    title="Ticket Closed",
                    description=f"Your ticket **{interaction.channel.name}** in **{interaction.guild.name}** has been closed.\nAttached is your transcript for your reference.",
                    color=discord.Color.blue()
                )
                await owner.send(embed=dm_embed, file=discord.File(io.BytesIO(transcript_bytes), filename=f"transcript-{interaction.channel.name}.txt"))
            except discord.Forbidden:
                pass # Owner has DMs closed

        # Log to mod-logs
        log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
        if log_channel:
            embed = discord.Embed(title="Ticket Closed", description=f"Ticket closed by {interaction.user.mention}", color=discord.Color.red())
            embed.add_field(name="Ticket", value=interaction.channel.name)
            if owner:
                embed.add_field(name="Owner", value=owner.mention)
            await log_channel.send(embed=embed, file=discord.File(io.BytesIO(transcript_bytes), filename=f"transcript-{interaction.channel.name}.txt"))

        await discord.utils.sleep_until(discord.utils.utcnow() + datetime.timedelta(seconds=5))
        await interaction.channel.delete()

class TicketSystem(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="adduser", description="Add a user to the current ticket")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def add_user_cmd(self, interaction: discord.Interaction, member: discord.Member):
        if not interaction.channel.name.startswith(("support-", "report-")):
            return await interaction.response.send_message("This command can only be used in ticket channels.", ephemeral=True)
        
        await interaction.channel.set_permissions(member, read_messages=True, send_messages=True)
        await interaction.response.send_message(f"Successfully added {member.mention} to the ticket.", ephemeral=False)

    @app_commands.command(name="supportrole", description="Set the support role for tickets (Admin only)")
    @app_commands.checks.has_permissions(administrator=True)
    async def support_role_cmd(self, interaction: discord.Interaction, role: discord.Role):
        config = load_config()
        config["support_role_id"] = role.id
        save_config(config)
        await interaction.response.send_message(f"Support role set to {role.mention}", ephemeral=True)

    @app_commands.command(name="setcategories", description="Set the categories for support and report tickets")
    @app_commands.checks.has_permissions(administrator=True)
    async def set_categories(self, interaction: discord.Interaction, support_cat: discord.CategoryChannel, report_cat: discord.CategoryChannel):
        config = load_config()
        config["support_category_id"] = support_cat.id
        config["report_category_id"] = report_cat.id
        save_config(config)
        await interaction.response.send_message(f"Categories set: Support -> {support_cat.mention}, Report -> {report_cat.mention}", ephemeral=True)

    @app_commands.command(name="ticket", description="Open a support ticket")
    async def ticket_slash(self, interaction: discord.Interaction):
        await self.create_ticket(interaction, ticket_type="support")

    async def create_ticket(self, ctx_or_interaction, ticket_type="support"):
        # Determine if it's an interaction or context
        is_interaction = isinstance(ctx_or_interaction, discord.Interaction)
        user = ctx_or_interaction.user if is_interaction else ctx_or_interaction.author
        guild = ctx_or_interaction.guild

        if is_interaction:
            # Check if interaction already responded
            if not ctx_or_interaction.response.is_done():
                reply = ctx_or_interaction.response.send_message
            else:
                reply = ctx_or_interaction.followup.send
        else:
            reply = ctx_or_interaction.send

        config = load_config()
        
        # Determine category
        category_id = config.get(f"{ticket_type}_category_id")
        category = guild.get_channel(category_id) if category_id else None

        support_role_id = config.get("support_role_id")
        support_role = None
        if support_role_id:
            support_role = guild.get_role(support_role_id)
        
        if not support_role:
            support_role = discord.utils.get(guild.roles, name="Support")
            if not support_role:
                support_role = discord.utils.get(guild.roles, permissions=discord.Permissions(administrator=True))
                if not support_role:
                    return await reply("Setup Error: Please use `/supportrole` to set a support role or create a role named 'Support'.", ephemeral=True)

        # Create overwrites
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            support_role: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }

        # User friendly interface setup
        if ticket_type == "support":
            embed_color = discord.Color.blue()
            description = (
                f"Welcome to Support, {user.mention}!\n\n"
                "🛡️ **Staff will be with you shortly.**\n"
                "Please describe your issue in detail below to help us assist you faster.\n\n"
                "**Controls:**\n"
                "🙋‍♂️ `Claim` - Staff will claim this ticket\n"
                "🔒 `Close` - Finalize and delete ticket\n\n"
                "💡 *Staff can use `/adduser @user` to add others.*"
            )
        else:
            embed_color = discord.Color.red()
            description = (
                f"Welcome to User Reporting, {user.mention}!\n\n"
                "📢 **Please provide details about the report.**\n"
                "Include User ID, evidence (links/screenshots), and a brief description.\n\n"
                "**Controls:**\n"
                "🙋‍♂️ `Claim` - Staff will claim this report\n"
                "🔒 `Close` - Finalize and delete ticket\n\n"
                "💡 *Staff can use `/adduser @user` to add others.*"
            )

        channel = await guild.create_text_channel(
            name=f"{ticket_type}-{user.name}",
            overwrites=overwrites,
            category=category,
            topic=str(user.id),
            reason=f"{ticket_type.capitalize()} Ticket for {user}"
        )

        await reply(f"Ticket created: {channel.mention}", ephemeral=True)
        
        embed = discord.Embed(
            title=f"New {ticket_type.capitalize()} Ticket",
            description=description,
            color=embed_color
        )
        embed.set_footer(text="Ticket Owner ID: " + str(user.id))
        embed.timestamp = discord.utils.utcnow()
        
        await channel.send(content=f"{user.mention} {support_role.mention}", embed=embed, view=TicketView())

async def setup(bot):
    await bot.add_cog(TicketSystem(bot))
