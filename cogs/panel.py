import discord
from discord.ext import commands
from discord import ui
from discord import app_commands

# We need to import the logic from other cogs if possible, or duplicate/share it.
# Ideally, we'd restructure to have shared services, but for now we'll invoke commands or replicate logic deeply.
# Easier approach: Use the bot's get_cog method to call functions on other cogs.



class ModActionsView(ui.View):
    def __init__(self, target_user: discord.User):
        super().__init__(timeout=None)
        self.target_user = target_user

    @ui.button(label="Ban", style=discord.ButtonStyle.danger, emoji="🔨")
    async def ban_user(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.ban_members:
            return await interaction.response.send_message("You do not have permission to ban members.", ephemeral=True)
        
        try:
            await interaction.guild.ban(self.target_user, reason=f"Banned by {interaction.user} via Report Panel")
            await interaction.response.send_message(f"Successfully banned {self.target_user.mention}.", ephemeral=True)
            button.disabled = True
            await interaction.message.edit(view=self)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to ban this user.", ephemeral=True)

    @ui.button(label="Kick", style=discord.ButtonStyle.danger, emoji="👢")
    async def kick_user(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.kick_members:
            return await interaction.response.send_message("You do not have permission to kick members.", ephemeral=True)

        try:
            await interaction.guild.kick(self.target_user, reason=f"Kicked by {interaction.user} via Report Panel")
            await interaction.response.send_message(f"Successfully kicked {self.target_user.mention}.", ephemeral=True)
            button.disabled = True
            await interaction.message.edit(view=self)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to kick this user.", ephemeral=True)

    @ui.button(label="Timeout (1h)", style=discord.ButtonStyle.secondary, emoji="⏳")
    async def timeout_user(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.moderate_members:
            return await interaction.response.send_message("You do not have permission to timeout members.", ephemeral=True)

        try:
            import datetime
            duration = datetime.timedelta(hours=1)
            await self.target_user.timeout(duration, reason=f"Timed out by {interaction.user} via Report Panel")
            await interaction.response.send_message(f"Successfully timed out {self.target_user.mention} for 1 hour.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("I do not have permission to timeout this user.", ephemeral=True)


class ReportReasonModal(ui.Modal, title="Report User"):
    reason_select = ui.TextInput(
        label="Common Reason (Optional)", 
        placeholder="e.g. Rule Violation, Spam, Harassment...", 
        required=False
    )
    details = ui.TextInput(
        label="Details & Reason", 
        placeholder="Why are you reporting them? Provide as much detail as possible.", 
        style=discord.TextStyle.paragraph, 
        required=True
    )
    evidence = ui.TextInput(
        label="Evidence (Links/Details)", 
        placeholder="Please provide proof (e.g. message links, screenshots)...", 
        style=discord.TextStyle.paragraph, 
        required=True
    )

    def __init__(self, target_user: discord.User):
        super().__init__()
        self.target_user = target_user

    async def on_submit(self, interaction: discord.Interaction):
        # Ensure mod-logs channel exists
        log_channel = discord.utils.get(interaction.guild.text_channels, name="mod-logs")
        if not log_channel:
            # Create if missing
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.guild.me: discord.PermissionOverwrite(read_messages=True)
            }
            try:
                log_channel = await interaction.guild.create_text_channel("mod-logs", overwrites=overwrites)
            except discord.Forbidden:
                return await interaction.response.send_message("Report failed: Missing `#mod-logs` and I lack permissions to create it.", ephemeral=True)

        main_reason = self.reason_select.value if self.reason_select.value else "General Report"
        
        embed = discord.Embed(title=f"User Report: {main_reason}", color=discord.Color.red())
        embed.add_field(name="Reported User", value=f"{self.target_user.mention} (`{self.target_user.id}`)", inline=False)
        embed.add_field(name="Reported By", value=interaction.user.mention, inline=False)
        embed.add_field(name="Details", value=self.details.value, inline=False)
        embed.add_field(name="Evidence", value=self.evidence.value, inline=False)
        embed.timestamp = interaction.created_at
        
        view = ModActionsView(self.target_user)
        await log_channel.send(embed=embed, view=view)
        await interaction.response.send_message("Thank you for your report. Our staff will review it shortly.", ephemeral=True)

class ReportUserSelect(ui.UserSelect):
    def __init__(self):
        super().__init__(placeholder="Search or Select the user to report...", min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        target_user = self.values[0]
        # Open the modal
        await interaction.response.send_modal(ReportReasonModal(target_user=target_user))

class ReportUserView(ui.View):
    def __init__(self):
        super().__init__()
        self.add_item(ReportUserSelect())

class SuggestionModal(ui.Modal, title="Make a Suggestion"):
    suggestion = ui.TextInput(label="Suggestion", placeholder="What's your idea?", style=discord.TextStyle.paragraph, required=True)

    async def on_submit(self, interaction: discord.Interaction):
        channel = discord.utils.get(interaction.guild.text_channels, name="suggestions")
        if channel:
            embed = discord.Embed(title="New Suggestion", description=self.suggestion.value, color=discord.Color.purple())
            embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
            embed.timestamp = interaction.created_at
            msg = await channel.send(embed=embed)
            await msg.add_reaction("👍")
            await msg.add_reaction("👎")
            await interaction.response.send_message("Suggestion sent!", ephemeral=True)
        else:
            await interaction.response.send_message("Suggestion noted, but #suggestions channel not found.", ephemeral=True)


class FAQSelect(ui.Select):
    def __init__(self, faq_data):
        options = [
            discord.SelectOption(label=topic.upper(), value=topic, description=f"Get help with {topic}")
            for topic in faq_data.keys()
        ]
        super().__init__(placeholder="Select a topic needed...", min_values=1, max_values=1, options=options)
        self.faq_data = faq_data

    async def callback(self, interaction: discord.Interaction):
        topic = self.values[0]
        answer = self.faq_data.get(topic, "Answer not found.")
        embed = discord.Embed(title=f"FAQ: {topic.upper()}", description=answer, color=discord.Color.green())
        await interaction.response.send_message(embed=embed, ephemeral=True)

class FAQView(ui.View):
    def __init__(self, faq_data):
        super().__init__()
        self.add_item(FAQSelect(faq_data))

    @ui.button(label="Report User", style=discord.ButtonStyle.red, custom_id="panel:report", emoji="📢")
    async def report_user(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_message("Select the user to report:", view=ReportUserView(), ephemeral=True)

    @ui.button(label="Suggestion", style=discord.ButtonStyle.grey, custom_id="panel:suggest", emoji="💡")
    async def make_suggestion(self, interaction: discord.Interaction, button: ui.Button):
         await interaction.response.send_modal(SuggestionModal())

class SupportPanelView(ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @ui.button(label="Open Ticket", style=discord.ButtonStyle.green, custom_id="panel:ticket", emoji="📩")
    async def open_ticket(self, interaction: discord.Interaction, button: ui.Button):
        # Call the existing logic in TicketSystem
        ticket_cog = self.bot.get_cog("TicketSystem")
        if ticket_cog:
            await ticket_cog.create_ticket(interaction, ticket_type="support")
        else:
            await interaction.response.send_message("Ticket system error.", ephemeral=True)

    @ui.button(label="FAQ", style=discord.ButtonStyle.blurple, custom_id="panel:faq", emoji="❓")
    async def view_faq(self, interaction: discord.Interaction, button: ui.Button):
        faq_cog = self.bot.get_cog("FAQSystem")
        if faq_cog:
            view = FAQView(faq_cog.faqs)
            await interaction.response.send_message("Select a topic below:", view=view, ephemeral=True)
        else:
            await interaction.response.send_message("FAQ system error.", ephemeral=True)

    @ui.button(label="Report User", style=discord.ButtonStyle.red, custom_id="panel:report", emoji="📢")
    async def report_user(self, interaction: discord.Interaction, button: ui.Button):
        # The user wanted report tickets in the report category.
        # We'll make this button open a report ticket instead of just logging to mod-logs,
        # or we can keep the modal but have it create a ticket.
        # Given "report ticket in report", let's make it create a ticket.
        ticket_cog = self.bot.get_cog("TicketSystem")
        if ticket_cog:
            await ticket_cog.create_ticket(interaction, ticket_type="report")
        else:
            await interaction.response.send_message("Ticket system error.", ephemeral=True)

    @ui.button(label="Suggestion", style=discord.ButtonStyle.grey, custom_id="panel:suggest", emoji="💡")
    async def make_suggestion(self, interaction: discord.Interaction, button: ui.Button):
         await interaction.response.send_modal(SuggestionModal())

class Panel(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="setup_panel")
    @commands.has_permissions(administrator=True)
    async def setup_panel(self, ctx):
        await self._send_panel(ctx)

    @app_commands.command(name="setup_panel", description="Post the support panel in this channel")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_panel_slash(self, interaction: discord.Interaction):
        await self._send_panel(interaction)

    async def _send_panel(self, ctx_or_interaction):
        embed = discord.Embed(title="Server Support Panel", description="Click a button below to get started!", color=discord.Color.blue())
        embed.add_field(name="📩 Tickets", value="Get private support.", inline=True)
        embed.add_field(name="❓ FAQ", value="Common questions.", inline=True)
        embed.add_field(name="📢 Report", value="Report rule breakers.", inline=True)
        embed.add_field(name="💡 Suggest", value="Share your ideas.", inline=True)
        
        view = SupportPanelView(self.bot)
        
        if isinstance(ctx_or_interaction, discord.Interaction):
            await ctx_or_interaction.response.send_message("Panel sent!", ephemeral=True)
            await ctx_or_interaction.channel.send(embed=embed, view=view)
        else:
             await ctx_or_interaction.send(embed=embed, view=view)

async def setup(bot):
    await bot.add_cog(Panel(bot))
