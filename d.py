import discord
from discord.ext import commands
from discord import ui, ButtonStyle, app_commands
import asyncio
import json
import os
from datetime import datetime, timedelta

# Настройки
TOKEN = 'MTQ0MjEyODU1MzA1NDU3MjYyNw.Gb-4lE.nnc2cIrcEanFFPeltfLwOMYX9XrxLDX72zbT-I'  # ЗАМЕНИТЕ!
OWNER_ID = 1406655310399013015  # Ваш ID

# ID ролей для команды /action
ALLOWED_ROLE_IDS = [1442117046530867331, 1442117075962302494, 1442117143931125831]

# Цены для донатов
PRICES = {
    "privileges": {
        "Модератор": 500,
        "Администратор": 1500,
        "Создатель": 2500
    },
    "minutes": {
        "1000 минут": 500,
        "5000 минут": 2000,
        "10000 минут": 3500
    },
    "fractions": {
        "Скоро будет...": 0
    }
}

# ПРАВИЛЬНЫЕ ИНТЕНТЫ
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True
intents.moderation = True

bot = commands.Bot(command_prefix='/', intents=intents, help_command=None)

# Файлы для хранения данных
DONATE_COUNTER_FILE = 'donate_counter.json'
BLACKLIST_FILE = 'blacklist.json'
COMPLAINT_COUNTER_FILE = 'complaint_counter.json'
APPEAL_COUNTER_FILE = 'appeal_counter.json'
WARNINGS_FILE = 'warnings.json'
MUTES_FILE = 'mutes.json'
LOG_CHANNELS_FILE = 'log_channels.json'  # Файл для хранения каналов логов


# ========== ФУНКЦИИ ДЛЯ ЛОГ-КАНАЛОВ ==========
async def get_log_channels():
    try:
        with open(LOG_CHANNELS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []


async def save_log_channels(channels):
    with open(LOG_CHANNELS_FILE, 'w', encoding='utf-8') as f:
        json.dump(channels, f, ensure_ascii=False, indent=2)


async def add_log_channel(channel_id: int):
    channels = await get_log_channels()
    if channel_id not in channels:
        channels.append(channel_id)
        await save_log_channels(channels)
    return channels


async def remove_log_channel(channel_id: int):
    channels = await get_log_channels()
    if channel_id in channels:
        channels.remove(channel_id)
        await save_log_channels(channels)
    return channels


async def send_to_logs(embed):
    """Отправляет embed во все зарегистрированные каналы логов"""
    channels = await get_log_channels()
    for channel_id in channels:
        try:
            channel = bot.get_channel(channel_id)
            if channel:
                await channel.send(embed=embed)
        except:
            continue


# ========== ФУНКЦИИ ДЛЯ СЧЕТЧИКОВ ==========
async def get_counter(filename):
    try:
        with open(filename, 'r') as f:
            data = json.load(f)
        number = data.get('counter', 0) + 1
    except:
        number = 1

    with open(filename, 'w') as f:
        json.dump({'counter': number}, f)
    return number


# ========== ФУНКЦИИ ДЛЯ МУТОВ (ТАЙМ-АУТ) ==========
async def get_mutes():
    try:
        with open(MUTES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


async def save_mutes(mutes):
    with open(MUTES_FILE, 'w', encoding='utf-8') as f:
        json.dump(mutes, f, ensure_ascii=False, indent=2)


async def add_mute(user_id: int, guild_id: int, moderator_id: int, reason: str, duration_minutes: int):
    mutes = await get_mutes()

    mute_data = {
        'guild_id': guild_id,
        'moderator_id': moderator_id,
        'reason': reason,
        'timestamp': datetime.now().isoformat(),
        'duration': duration_minutes,
        'end_time': (datetime.now() + timedelta(minutes=duration_minutes)).isoformat()
    }

    mutes[str(user_id)] = mute_data
    await save_mutes(mutes)
    return mute_data


async def remove_mute(user_id: int):
    mutes = await get_mutes()
    user_id_str = str(user_id)

    if user_id_str in mutes:
        del mutes[user_id_str]
        await save_mutes(mutes)
        return True
    return False


# ========== ФУНКЦИИ ДЛЯ ПРЕДУПРЕЖДЕНИЙ ==========
async def get_warnings():
    try:
        with open(WARNINGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


async def save_warnings(warnings):
    with open(WARNINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(warnings, f, ensure_ascii=False, indent=2)


async def add_warning(user_id: int, moderator_id: int, reason: str):
    warnings = await get_warnings()
    user_id_str = str(user_id)

    if user_id_str not in warnings:
        warnings[user_id_str] = []

    warning_data = {
        'id': len(warnings[user_id_str]) + 1,
        'moderator_id': moderator_id,
        'reason': reason,
        'timestamp': datetime.now().isoformat(),
        'active': True
    }
    warnings[user_id_str].append(warning_data)
    await save_warnings(warnings)
    return warning_data


async def remove_warning(user_id: int, warning_id: int = None):
    warnings = await get_warnings()
    user_id_str = str(user_id)

    if user_id_str not in warnings:
        return False

    if warning_id:
        # Удаляем конкретное предупреждение
        for warning in warnings[user_id_str]:
            if warning['id'] == warning_id:
                warning['active'] = False
                await save_warnings(warnings)
                return True
    else:
        # Удаляем все предупреждения
        for warning in warnings[user_id_str]:
            warning['active'] = False
        await save_warnings(warnings)
        return True

    return False


async def get_active_warnings_count(user_id: int):
    warnings = await get_warnings()
    user_id_str = str(user_id)

    if user_id_str not in warnings:
        return 0

    active_warnings = [w for w in warnings[user_id_str] if w.get('active', True)]
    return len(active_warnings)


async def get_active_warnings(user_id: int):
    warnings = await get_warnings()
    user_id_str = str(user_id)

    if user_id_str not in warnings:
        return []

    return [w for w in warnings[user_id_str] if w.get('active', True)]


# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def is_owner():
    async def predicate(ctx):
        return ctx.author.id == OWNER_ID

    return commands.check(predicate)


def has_allowed_role():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        user_roles = [role.id for role in ctx.author.roles]
        return any(role_id in ALLOWED_ROLE_IDS for role_id in user_roles)

    return commands.check(predicate)


# ========== КЛАССЫ ДЛЯ ЗАКРЫТИЯ КАНАЛОВ ==========
class CloseDonateView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='🔒 Закрыть донат', style=ButtonStyle.danger, custom_id='close_donate_btn')
    async def close_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Только администраторы могут закрывать донаты!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🔒 Донат закрыт",
            description=f"Донат закрыт администратором {interaction.user.mention}\nКанал будет удален через 5 секунд...",
            color=0xff0000,
            timestamp=datetime.now()
        )
        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(5)
        await interaction.channel.delete()


class CloseComplaintView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='🔒 Закрыть жалобу', style=ButtonStyle.danger, custom_id='close_complaint_btn')
    async def close_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Только администраторы могут закрывать жалобы!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🔒 Жалоба закрыта",
            description=f"Жалоба закрыта администратором {interaction.user.mention}\nКанал будет удален через 5 секунд...",
            color=0xff0000,
            timestamp=datetime.now()
        )
        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(5)
        await interaction.channel.delete()


class CloseAppealView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='🔒 Закрыть апелляцию', style=ButtonStyle.danger, custom_id='close_appeal_btn')
    async def close_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Только администраторы могут закрывать апелляции!",
                                                    ephemeral=True)
            return

        embed = discord.Embed(
            title="🔒 Апелляция закрыта",
            description=f"Апелляция закрыта администратором {interaction.user.mention}\nКанал будет удален через 5 секунд...",
            color=0xff0000,
            timestamp=datetime.now()
        )
        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(5)
        await interaction.channel.delete()


# ========== КЛАССЫ ДЛЯ ДОНАТОВ ==========
class PrivilegeSelectView(ui.View):
    def __init__(self, nickname: str, user: discord.Member):
        super().__init__(timeout=60)
        self.nickname = nickname
        self.user = user

    @ui.button(label='Модератор (500 руб)', style=ButtonStyle.primary)
    async def moderator_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "Модератор")

    @ui.button(label='Администратор (1500 руб)', style=ButtonStyle.success)
    async def admin_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "Администратор")

    @ui.button(label='Создатель (2500 руб)', style=ButtonStyle.danger)
    async def creator_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "Создатель")

    async def create_donate_channel(self, interaction: discord.Interaction, item: str):
        donate_number = await get_counter(DONATE_COUNTER_FILE)
        guild = interaction.guild

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            self.user: discord.PermissionOverwrite(read_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }

        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True)

        category = discord.utils.get(guild.categories, name="Донаты")
        if not category:
            category = await guild.create_category("Донаты")

        channel = await guild.create_text_channel(
            f'донат-{donate_number}',
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title=f"🎁 Донат #{donate_number}",
            color=0x00ff00,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Покупатель", value=f"{self.user.mention}", inline=False)
        embed.add_field(name="🎮 Ник в Roblox", value=self.nickname, inline=False)
        embed.add_field(name="📦 Тип доната", value=f"Привилегия: {item}", inline=False)

        price = PRICES["privileges"].get(item, 0)
        embed.add_field(name="💰 Стоимость", value=f"{price} руб.", inline=False)

        instructions = """
**📋 Инструкция по оплате:**

1. **Переведите всю сумму сюда:** https://pay.cloudtips.ru/p/7fc16c23
2. **Скиньте чек** в этот канал (скриншот перевода)
3. **Донат выдаётся в течении 24 часов**

⏰ После оплаты ожидайте выдачи доната!
        """
        embed.add_field(name="ℹ️ Инструкция", value=instructions, inline=False)

        close_view = CloseDonateView()
        await channel.send(embed=embed, view=close_view)
        await channel.send(f"{self.user.mention} - ваш канал для доната создан!")

        # Логирование
        log_embed = discord.Embed(
            title="📝 Новый донат",
            color=0xffff00,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Номер", value=donate_number, inline=True)
        log_embed.add_field(name="Пользователь", value=self.user.name, inline=True)
        log_embed.add_field(name="Тип", value=f"Привилегия: {item}", inline=True)
        log_embed.add_field(name="Канал", value=channel.mention, inline=True)
        await send_to_logs(log_embed)

        await interaction.response.edit_message(
            content=f"✅ Ваш донат #{donate_number} создан! Перейдите в канал {channel.mention}",
            view=None
        )


class MinutesSelectView(ui.View):
    def __init__(self, nickname: str, user: discord.Member):
        super().__init__(timeout=60)
        self.nickname = nickname
        self.user = user

    @ui.button(label='1000 минут (500 руб)', style=ButtonStyle.primary)
    async def min_1000_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "1000 минут")

    @ui.button(label='5000 минут (2000 руб)', style=ButtonStyle.success)
    async def min_5000_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "5000 минут")

    @ui.button(label='10000 минут (3500 руб)', style=ButtonStyle.danger)
    async def min_10000_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self.create_donate_channel(interaction, "10000 минут")

    async def create_donate_channel(self, interaction: discord.Interaction, item: str):
        donate_number = await get_counter(DONATE_COUNTER_FILE)
        guild = interaction.guild

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            self.user: discord.PermissionOverwrite(read_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }

        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True)

        category = discord.utils.get(guild.categories, name="Донаты")
        if not category:
            category = await guild.create_category("Донаты")

        channel = await guild.create_text_channel(
            f'донат-{donate_number}',
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title=f"🎁 Донат #{donate_number}",
            color=0x00ff00,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Покупатель", value=f"{self.user.mention}", inline=False)
        embed.add_field(name="🎮 Ник в Roblox", value=self.nickname, inline=False)
        embed.add_field(name="📦 Тип доната", value=f"Минуты: {item}", inline=False)

        price = PRICES["minutes"].get(item, 0)
        embed.add_field(name="💰 Стоимость", value=f"{price} руб.", inline=False)

        instructions = """
**📋 Инструкция по оплате:**

1. **Переведите всю сумму сюда:** https://pay.cloudtips.ru/p/7fc16c23
2. **Скиньте чек** в этот канал (скриншот перевода)
3. **Донат выдаётся в течении 24 часов**

⏰ После оплаты ожидайте выдачи доната!
        """
        embed.add_field(name="ℹ️ Инструкция", value=instructions, inline=False)

        close_view = CloseDonateView()
        await channel.send(embed=embed, view=close_view)
        await channel.send(f"{self.user.mention} - ваш канал для доната создан!")

        # Логирование
        log_embed = discord.Embed(
            title="📝 Новый донат",
            color=0xffff00,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Номер", value=donate_number, inline=True)
        log_embed.add_field(name="Пользователь", value=self.user.name, inline=True)
        log_embed.add_field(name="Тип", value=f"Минуты: {item}", inline=True)
        log_embed.add_field(name="Канал", value=channel.mention, inline=True)
        await send_to_logs(log_embed)

        await interaction.response.edit_message(
            content=f"✅ Ваш донат #{donate_number} создан! Перейдите в канал {channel.mention}",
            view=None
        )


class FractionsSelectView(ui.View):
    def __init__(self, nickname: str, user: discord.Member):
        super().__init__(timeout=60)
        self.nickname = nickname
        self.user = user

    @ui.button(label='Скоро будет...', style=ButtonStyle.secondary)
    async def fractions_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.edit_message(
            content="❌ Раздел фракций пока в разработке! Следите за обновлениями.",
            view=None
        )


# Основное меню донатов
class DonateView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='🎁 Привилегия', style=ButtonStyle.primary, custom_id='privilege_btn')
    async def privilege_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = NicknameModal("Привилегия", interaction.user)
        await interaction.response.send_modal(modal)

    @ui.button(label='⏰ Минуты', style=ButtonStyle.success, custom_id='minutes_btn')
    async def minutes_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = NicknameModal("Минуты", interaction.user)
        await interaction.response.send_modal(modal)

    @ui.button(label='🏛️ Фракции', style=ButtonStyle.secondary, custom_id='fractions_btn')
    async def fractions_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = NicknameModal("Фракции", interaction.user)
        await interaction.response.send_modal(modal)


class NicknameModal(ui.Modal, title='Введите ваш ник в Roblox'):
    def __init__(self, donate_type: str, user: discord.Member):
        super().__init__()
        self.donate_type = donate_type
        self.user = user

        self.nickname = ui.TextInput(
            label='Ник в Roblox',
            placeholder='Введите ваш никнейм в Roblox...',
            max_length=32,
            required=True
        )
        self.add_item(self.nickname)

    async def on_submit(self, interaction: discord.Interaction):
        if not self.nickname.value.strip():
            await interaction.response.send_message("❌ Пожалуйста, введите ваш ник в Roblox!", ephemeral=True)
            return

        if self.donate_type == "Привилегия":
            view = PrivilegeSelectView(self.nickname.value, self.user)
            await interaction.response.send_message(
                f"🎁 Выберите привилегию для **{self.nickname.value}**:",
                view=view,
                ephemeral=True
            )
        elif self.donate_type == "Минуты":
            view = MinutesSelectView(self.nickname.value, self.user)
            await interaction.response.send_message(
                f"⏰ Выберите количество минут для **{self.nickname.value}**:",
                view=view,
                ephemeral=True
            )
        else:
            view = FractionsSelectView(self.nickname.value, self.user)
            await interaction.response.send_message(
                f"🏛️ Выберите фракцию для **{self.nickname.value}**:",
                view=view,
                ephemeral=True
            )


# ========== КЛАССЫ ДЛЯ ЖАЛОБ ==========
class ComplaintModal(ui.Modal, title='Подача жалобы'):
    def __init__(self, user: discord.Member):
        super().__init__()
        self.user = user

        self.roblox_nick = ui.TextInput(
            label='Ваш ник в Roblox',
            placeholder='Введите ваш никнейм в Roblox...',
            max_length=32,
            required=True
        )
        self.add_item(self.roblox_nick)

        self.where_violation = ui.TextInput(
            label='Где нарушение (Роблокс/Дискорд)',
            placeholder='Напишите "Роблокс" или "Дискорд"...',
            max_length=10,
            required=True
        )
        self.add_item(self.where_violation)

        self.is_admin = ui.TextInput(
            label='Нарушитель является администратором?',
            placeholder='Напишите "Да" или "Нет"...',
            max_length=3,
            required=True
        )
        self.add_item(self.is_admin)

        self.violator_nick = ui.TextInput(
            label='Ник нарушителя',
            placeholder='Введите ник нарушителя...',
            max_length=32,
            required=True
        )
        self.add_item(self.violator_nick)

    async def on_submit(self, interaction: discord.Interaction):
        complaint_number = await get_counter(COMPLAINT_COUNTER_FILE)
        guild = interaction.guild

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            self.user: discord.PermissionOverwrite(read_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }

        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True)

        category = discord.utils.get(guild.categories, name="Жалобы")
        if not category:
            category = await guild.create_category("Жалобы")

        channel = await guild.create_text_channel(
            f'жалоба-{complaint_number}',
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title=f"🛑 Жалоба #{complaint_number}",
            color=0xff0000,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Подавший жалобу", value=f"{self.user.mention}", inline=False)
        embed.add_field(name="🎮 Ник в Roblox", value=self.roblox_nick.value, inline=False)
        embed.add_field(name="📍 Место нарушения", value=self.where_violation.value, inline=False)
        embed.add_field(name="🛡️ Нарушитель - администратор", value=self.is_admin.value, inline=False)
        embed.add_field(name="🚫 Ник нарушителя", value=self.violator_nick.value, inline=False)

        close_view = CloseComplaintView()
        await channel.send("**📢 Новая жалоба!**", embed=embed, view=close_view)
        await channel.send(f"{self.user.mention} - ваша жалоба создана!")

        # Логирование
        log_embed = discord.Embed(
            title="🛑 Новая жалоба",
            color=0xff0000,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Номер", value=complaint_number, inline=True)
        log_embed.add_field(name="Пользователь", value=self.user.name, inline=True)
        log_embed.add_field(name="Канал", value=channel.mention, inline=True)
        await send_to_logs(log_embed)

        await interaction.response.send_message(
            f"✅ Ваша жалоба #{complaint_number} создана! Перейдите в канал {channel.mention}",
            ephemeral=True
        )


# Класс для кнопок жалоб
class ComplaintView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='📝 Подать жалобу', style=ButtonStyle.danger, custom_id='complaint_btn')
    async def complaint_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = ComplaintModal(interaction.user)
        await interaction.response.send_modal(modal)


# ========== КЛАССЫ ДЛЯ АПЕЛЛЯЦИЙ ==========
class AppealModal(ui.Modal, title='Подача апелляции'):
    def __init__(self, user: discord.Member):
        super().__init__()
        self.user = user

        self.roblox_nick = ui.TextInput(
            label='Ваш ник в Roblox',
            placeholder='Введите ваш никнейм в Roblox...',
            max_length=32,
            required=True
        )
        self.add_item(self.roblox_nick)

        self.where_punishment = ui.TextInput(
            label='Где выдано наказание (Роблокс/Дискорд)',
            placeholder='Напишите "Роблокс" или "Дискорд"...',
            max_length=10,
            required=True
        )
        self.add_item(self.where_punishment)

        self.punisher_nick = ui.TextInput(
            label='Ник того, кто выдал наказание',
            placeholder='Введите ник администратора...',
            max_length=32,
            required=True
        )
        self.add_item(self.punisher_nick)

    async def on_submit(self, interaction: discord.Interaction):
        appeal_number = await get_counter(APPEAL_COUNTER_FILE)
        guild = interaction.guild

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            self.user: discord.PermissionOverwrite(read_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }

        for role in guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True)

        category = discord.utils.get(guild.categories, name="Апелляции")
        if not category:
            category = await guild.create_category("Апелляции")

        channel = await guild.create_text_channel(
            f'апелляция-{appeal_number}',
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(
            title=f"📝 Апелляция #{appeal_number}",
            color=0xffff00,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Подавший апелляцию", value=f"{self.user.mention}", inline=False)
        embed.add_field(name="🎮 Ник в Roblox", value=self.roblox_nick.value, inline=False)
        embed.add_field(name="📍 Место наказания", value=self.where_punishment.value, inline=False)
        embed.add_field(name="🛡️ Кто выдал наказание", value=self.punisher_nick.value, inline=False)

        close_view = CloseAppealView()
        await channel.send("**📢 Новая апелляция!**", embed=embed, view=close_view)
        await channel.send(f"{self.user.mention} - ваша апелляция создана!")

        # Логирование
        log_embed = discord.Embed(
            title="📝 Новая апелляция",
            color=0xffff00,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Номер", value=appeal_number, inline=True)
        log_embed.add_field(name="Пользователь", value=self.user.name, inline=True)
        log_embed.add_field(name="Канал", value=channel.mention, inline=True)
        await send_to_logs(log_embed)

        await interaction.response.send_message(
            f"✅ Ваша апелляция #{appeal_number} создана! Перейдите в канал {channel.mention}",
            ephemeral=True
        )


# Класс для кнопок апелляций
class AppealView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label='📄 Подать апелляцию', style=ButtonStyle.primary, custom_id='appeal_btn')
    async def appeal_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = AppealModal(interaction.user)
        await interaction.response.send_modal(modal)


# ========== КЛАССЫ ДЛЯ КОМАНДЫ /action ==========
class MuteDurationModal(ui.Modal, title='Время мута'):
    def __init__(self, action_type: str, target_user_id: int):
        super().__init__()
        self.action_type = action_type
        self.target_user_id = target_user_id

        self.duration = ui.TextInput(
            label='Длительность мута (в минутах)',
            placeholder='Введите число минут...',
            max_length=10,
            required=True
        )
        self.add_item(self.duration)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            duration = int(self.duration.value)
            if duration <= 0:
                await interaction.response.send_message("❌ Длительность должна быть больше 0!", ephemeral=True)
                return
        except ValueError:
            await interaction.response.send_message("❌ Введите число!", ephemeral=True)
            return

        modal = ReasonModal(self.action_type, self.target_user_id, duration)
        await interaction.response.send_modal(modal)


class RemoveWarningModal(ui.Modal, title='Снятие предупреждения'):
    def __init__(self, target_user_id: int):
        super().__init__()
        self.target_user_id = target_user_id

        self.warning_id = ui.TextInput(
            label='ID предупреждения (0 для всех)',
            placeholder='Введите номер предупреждения или 0 для всех',
            max_length=10,
            required=True
        )
        self.add_item(self.warning_id)

        self.reason = ui.TextInput(
            label='Причина снятия',
            placeholder='Введите причину снятия предупреждения...',
            style=discord.TextStyle.paragraph,
            max_length=500,
            required=True
        )
        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            warning_id = int(self.warning_id.value)
        except ValueError:
            await interaction.response.send_message("❌ Введите число!", ephemeral=True)
            return

        target_user = await bot.fetch_user(self.target_user_id)

        if warning_id == 0:
            # Снимаем все предупреждения
            success = await remove_warning(self.target_user_id)
            if success:
                embed = discord.Embed(
                    title=f"✅ Все предупреждения сняты",
                    color=0x00ff00,
                    timestamp=datetime.now()
                )
            else:
                embed = discord.Embed(
                    title=f"❌ Ошибка",
                    description="Не удалось снять предупреждения",
                    color=0xff0000,
                    timestamp=datetime.now()
                )
        else:
            # Снимаем конкретное предупреждение
            success = await remove_warning(self.target_user_id, warning_id)
            if success:
                embed = discord.Embed(
                    title=f"✅ Предупреждение #{warning_id} снято",
                    color=0x00ff00,
                    timestamp=datetime.now()
                )
            else:
                embed = discord.Embed(
                    title=f"❌ Ошибка",
                    description=f"Не удалось найти предупреждение #{warning_id}",
                    color=0xff0000,
                    timestamp=datetime.now()
                )

        embed.add_field(name="👤 Пользователь", value=f"{target_user.mention} ({target_user.id})", inline=False)
        embed.add_field(name="🛡️ Модератор", value=interaction.user.mention, inline=False)
        embed.add_field(name="📝 Причина снятия", value=self.reason.value, inline=False)

        await interaction.response.send_message(embed=embed)

        # Логирование
        log_embed = discord.Embed(
            title="📋 Лог снятия предупреждения",
            color=0x7289da,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Действие", value="Снятие предупреждения", inline=True)
        log_embed.add_field(name="Цель", value=f"{target_user.name} ({target_user.id})", inline=True)
        log_embed.add_field(name="Исполнитель", value=interaction.user.name, inline=True)
        log_embed.add_field(name="ID предупреждения", value="Все" if warning_id == 0 else str(warning_id), inline=True)
        log_embed.add_field(name="Причина", value=self.reason.value, inline=False)
        await send_to_logs(log_embed)


class ReasonModal(ui.Modal, title='Причина действия'):
    def __init__(self, action_type: str, target_user_id: int, duration: int = None):
        super().__init__()
        self.action_type = action_type
        self.target_user_id = target_user_id
        self.duration = duration

        self.reason = ui.TextInput(
            label=f'Причина {action_type.lower()}',
            placeholder='Введите причину действия...',
            style=discord.TextStyle.paragraph,
            max_length=500,
            required=True
        )
        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):
        guild = interaction.guild
        target_user = await bot.fetch_user(self.target_user_id)

        try:
            member = await guild.fetch_member(self.target_user_id)
        except discord.NotFound:
            member = None

        embed = discord.Embed(
            title=f"✅ Действие выполнено: {self.action_type}",
            color=0x00ff00,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Пользователь", value=f"{target_user.mention} ({target_user.id})", inline=False)
        embed.add_field(name="🛡️ Исполнитель", value=interaction.user.mention, inline=False)
        embed.add_field(name="📝 Причина", value=self.reason.value, inline=False)
        embed.add_field(name="⚡ Тип действия", value=self.action_type, inline=False)

        # Выполняем действие
        if self.action_type == "Бан":
            try:
                await guild.ban(target_user, reason=f"{interaction.user.name}: {self.reason.value}")
                embed.add_field(name="✅ Статус", value="Пользователь забанен", inline=False)
            except discord.Forbidden:
                embed.add_field(name="❌ Ошибка", value="Недостаточно прав для бана", inline=False)
                embed.color = 0xff0000
            except Exception as e:
                embed.add_field(name="❌ Ошибка", value=f"Произошла ошибка: {str(e)}", inline=False)
                embed.color = 0xff0000

        elif self.action_type == "Разбан":
            try:
                await guild.unban(target_user, reason=f"{interaction.user.name}: {self.reason.value}")
                embed.add_field(name="✅ Статус", value="Пользователь разбанен", inline=False)
            except discord.Forbidden:
                embed.add_field(name="❌ Ошибка", value="Недостаточно прав для разбана", inline=False)
                embed.color = 0xff0000
            except Exception as e:
                embed.add_field(name="❌ Ошибка", value=f"Произошла ошибка: {str(e)}", inline=False)
                embed.color = 0xff0000

        elif self.action_type == "Предупреждение":
            warning_data = await add_warning(self.target_user_id, interaction.user.id, self.reason.value)
            active_count = await get_active_warnings_count(self.target_user_id)

            embed.title = f"✅ Предупреждение выдано (#{warning_data['id']})"
            embed.add_field(name="📊 Активные предупреждения", value=f"**{active_count}/3**", inline=False)

            if active_count >= 3:
                embed.add_field(name="🚨 Внимание", value="Достигнут лимит предупреждений! Рекомендуется выдать бан.",
                                inline=False)

        elif self.action_type == "Мут":
            if not member:
                embed.add_field(name="❌ Ошибка", value="Пользователь не на сервере", inline=False)
                embed.color = 0xff0000
            else:
                try:
                    # Используем timeout вместо роли
                    duration_timedelta = timedelta(minutes=self.duration)
                    await member.timeout(duration_timedelta, reason=f"{interaction.user.name}: {self.reason.value}")

                    # Сохраняем в систему
                    await add_mute(self.target_user_id, guild.id, interaction.user.id, self.reason.value, self.duration)

                    embed.add_field(name="⏰ Длительность", value=f"{self.duration} минут", inline=False)
                    embed.add_field(name="✅ Статус", value="Мут выдан", inline=False)
                except discord.Forbidden:
                    embed.add_field(name="❌ Ошибка", value="Недостаточно прав для выдачи мута", inline=False)
                    embed.color = 0xff0000
                except Exception as e:
                    embed.add_field(name="❌ Ошибка", value=f"Произошла ошибка: {str(e)}", inline=False)
                    embed.color = 0xff0000

        elif self.action_type == "Снятие мута":
            if not member:
                embed.add_field(name="❌ Ошибка", value="Пользователь не на сервере", inline=False)
                embed.color = 0xff0000
            else:
                try:
                    # Снимаем timeout
                    await member.timeout(None, reason=f"{interaction.user.name}: {self.reason.value}")

                    # Удаляем из системы
                    await remove_mute(self.target_user_id)

                    embed.add_field(name="✅ Статус", value="Мут снят", inline=False)
                except discord.Forbidden:
                    embed.add_field(name="❌ Ошибка", value="Недостаточно прав для снятия мута", inline=False)
                    embed.color = 0xff0000
                except Exception as e:
                    embed.add_field(name="❌ Ошибка", value=f"Произошла ошибка: {str(e)}", inline=False)
                    embed.color = 0xff0000

        elif self.action_type == "Вечный бан":
            try:
                await guild.ban(target_user, reason=f"{interaction.user.name}: {self.reason.value}",
                                delete_message_days=7)
                embed.add_field(name="✅ Статус", value="Вечный бан выдан (сообщения удалены за 7 дней)", inline=False)
            except discord.Forbidden:
                embed.add_field(name="❌ Ошибка", value="Недостаточно прав для вечного бана", inline=False)
                embed.color = 0xff0000
            except Exception as e:
                embed.add_field(name="❌ Ошибка", value=f"Произошла ошибка: {str(e)}", inline=False)
                embed.color = 0xff0000

        await interaction.response.send_message(embed=embed)

        # Логирование
        log_embed = discord.Embed(
            title="📋 Лог действия",
            color=0x7289da,
            timestamp=datetime.now()
        )
        log_embed.add_field(name="Действие", value=self.action_type, inline=True)
        log_embed.add_field(name="Цель", value=f"{target_user.name} ({target_user.id})", inline=True)
        log_embed.add_field(name="Исполнитель", value=interaction.user.name, inline=True)
        log_embed.add_field(name="Причина", value=self.reason.value, inline=False)

        if self.action_type == "Предупреждение":
            active_count = await get_active_warnings_count(self.target_user_id)
            log_embed.add_field(name="Активные предупреждения", value=f"{active_count}/3", inline=True)
        elif self.action_type == "Мут" and self.duration:
            log_embed.add_field(name="Длительность", value=f"{self.duration} минут", inline=True)

        await send_to_logs(log_embed)


class ActionView(ui.View):
    def __init__(self, target_user_id: int):
        super().__init__(timeout=300)
        self.target_user_id = target_user_id

    @ui.button(label='🔨 Забанить', style=ButtonStyle.danger)
    async def ban_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message("❌ У вас нет прав для бана пользователей!", ephemeral=True)
            return
        modal = ReasonModal("Бан", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='🔓 Разбанить', style=ButtonStyle.success)
    async def unban_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message("❌ У вас нет прав для разбана пользователей!", ephemeral=True)
            return
        modal = ReasonModal("Разбан", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='⚠️ Выдать предупреждение', style=ButtonStyle.primary)
    async def warn_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = ReasonModal("Предупреждение", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='✅ Снять предупреждение', style=ButtonStyle.success)
    async def unwarn_button(self, interaction: discord.Interaction, button: ui.Button):
        modal = RemoveWarningModal(self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='🔇 Выдать мут', style=ButtonStyle.secondary)
    async def mute_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.moderate_members:
            await interaction.response.send_message("❌ У вас нет прав для выдачи мута!", ephemeral=True)
            return
        modal = MuteDurationModal("Мут", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='🔊 Снять мут', style=ButtonStyle.success)
    async def unmute_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.moderate_members:
            await interaction.response.send_message("❌ У вас нет прав для снятия мута!", ephemeral=True)
            return
        modal = ReasonModal("Снятие мута", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='💀 Вечный бан', style=ButtonStyle.danger)
    async def permaban_button(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message("❌ У вас нет прав для вечного бана!", ephemeral=True)
            return
        modal = ReasonModal("Вечный бан", self.target_user_id)
        await interaction.response.send_modal(modal)

    @ui.button(label='📊 Активные предупреждения', style=ButtonStyle.blurple)
    async def warnings_button(self, interaction: discord.Interaction, button: ui.Button):
        active_warnings_count = await get_active_warnings_count(self.target_user_id)
        active_warnings = await get_active_warnings(self.target_user_id)

        try:
            target_user = await bot.fetch_user(self.target_user_id)
            user_info = f"{target_user.mention} ({target_user.id})"
        except:
            user_info = f"ID: {self.target_user_id}"

        embed = discord.Embed(
            title=f"📊 Активные предупреждения",
            color=0x0099ff,
            timestamp=datetime.now()
        )
        embed.add_field(name="👤 Пользователь", value=user_info, inline=False)
        embed.add_field(name="📈 Статистика", value=f"**{active_warnings_count}/3** активных предупреждений",
                        inline=False)

        if active_warnings_count >= 3:
            embed.add_field(name="🚨 Статус", value="**ДОСТИГНУТ ЛИМИТ** - рекомендуется выдать бан", inline=False)
            embed.color = 0xff0000
        elif active_warnings_count == 2:
            embed.add_field(name="⚠️ Статус", value="**ВЫСОКИЙ УРОВЕНЬ** - следующее предупреждение = бан",
                            inline=False)
            embed.color = 0xff9900
        elif active_warnings_count == 1:
            embed.add_field(name="ℹ️ Статус", value="**НОРМАЛЬНЫЙ УРОВЕНЬ**", inline=False)
            embed.color = 0x00ff00
        else:
            embed.add_field(name="✅ Статус", value="**ЧИСТАЯ ИСТОРИЯ** - предупреждений нет", inline=False)
            embed.color = 0x00ff00

        if active_warnings:
            warnings_text = ""
            for warning in active_warnings:
                try:
                    mod = await bot.fetch_user(warning['moderator_id'])
                    mod_name = mod.name
                except:
                    mod_name = f"ID: {warning['moderator_id']}"

                timestamp = datetime.fromisoformat(warning['timestamp']).strftime("%d.%m.%Y %H:%M")
                warnings_text += f"**#{warning['id']}** - {timestamp}\n"
                warnings_text += f"Модератор: {mod_name}\n"
                warnings_text += f"Причина: {warning['reason']}\n\n"

            embed.add_field(name="📝 Детали предупреждений", value=warnings_text, inline=False)

        await interaction.response.send_message(embed=embed, ephemeral=True)


# ========== КОМАНДЫ ==========
# Команда /action
@bot.hybrid_command(name="action", description="Действия с пользователем")
@app_commands.describe(user_id="ID пользователя для действия")
@has_allowed_role()
async def action_command(ctx, user_id: str):
    try:
        user_id_int = int(user_id)
        target_user = await bot.fetch_user(user_id_int)

        embed = discord.Embed(
            title="⚡ Выберите действие",
            description=f"Пользователь: {target_user.mention} ({target_user.id})",
            color=0x7289da
        )

        active_warnings = await get_active_warnings_count(user_id_int)
        embed.add_field(name="📊 Активные предупреждения", value=f"**{active_warnings}/3**", inline=True)

        view = ActionView(user_id_int)
        await ctx.send(embed=embed, view=view, ephemeral=True)

    except ValueError:
        await ctx.send("❌ Неверный ID пользователя!", ephemeral=True)
    except discord.NotFound:
        await ctx.send("❌ Пользователь не найден!", ephemeral=True)
    except Exception as e:
        await ctx.send(f"❌ Произошла ошибка: {str(e)}", ephemeral=True)


# Команда /appel - создает меню апелляций
@bot.hybrid_command(name="appel", description="Создать меню подачи апелляций (только для владельца)")
@is_owner()
async def appel_command(ctx):
    embed = discord.Embed(
        title="📝 Подача апелляций",
        description="Если вы не согласны с выданным наказанием, нажмите кнопку ниже чтобы подать апелляцию",
        color=0xffff00
    )
    embed.add_field(name="📋 Что потребуется",
                    value="• Ваш ник в Roblox\n• Место наказания (Роблокс/Дискорд)\n• Ник администратора", inline=False)
    embed.add_field(name="⏰ Время рассмотрения", value="Апелляции рассматриваются в течение 48 часов", inline=False)

    await ctx.send(embed=embed, view=AppealView())
    await ctx.send("✅ Меню апелляций создано!", ephemeral=True)


# Команда /comp - создает меню жалоб
@bot.hybrid_command(name="comp", description="Создать меню подачи жалоб (только для владельца)")
@is_owner()
async def comp_command(ctx):
    embed = discord.Embed(
        title="🛑 Подача жалоб",
        description="Если вы столкнулись с нарушением правил, нажмите кнопку ниже чтобы подать жалобу",
        color=0xff0000
    )
    embed.add_field(name="📋 Что потребуется",
                    value="• Ваш ник в Roblox\n• Место нарушения (Роблокс/Дискорд)\n• Ник нарушителя", inline=False)
    embed.add_field(name="⏰ Время рассмотрения", value="Жалобы рассматриваются в течение 24 часов", inline=False)

    await ctx.send(embed=embed, view=ComplaintView())
    await ctx.send("✅ Меню жалоб создано!", ephemeral=True)


# Команда /donat - создает меню донатов
@bot.hybrid_command(name="donat", description="Создать меню донатов (только для владельца)")
@is_owner()
async def donat_command(ctx):
    embed = discord.Embed(
        title="🎮 Донат на наш проект Roblox",
        description="Выберите тип доната и следуйте инструкциям",
        color=0x7289da
    )
    privileges_text = "\n".join([f"• {k} - {v} руб." for k, v in PRICES["privileges"].items()])
    minutes_text = "\n".join([f"• {k} - {v} руб." for k, v in PRICES["minutes"].items()])
    fractions_text = "• Скоро будет..."

    embed.add_field(name="🎁 Привилегии", value=privileges_text, inline=True)
    embed.add_field(name="⏰ Минуты в игре", value=minutes_text, inline=True)
    embed.add_field(name="🏛️ Фракции", value=fractions_text, inline=True)
    embed.set_footer(text="Нажмите на кнопку ниже для оформления доната")

    await ctx.send(embed=embed, view=DonateView())
    await ctx.send("✅ Меню донатов создано!", ephemeral=True)


# Команда /log - добавляет канал для логов
@bot.hybrid_command(name="log", description="Добавить/удалить этот канал для логов (только для владельца)")
@is_owner()
async def log_command(ctx):
    channels = await get_log_channels()

    if ctx.channel.id in channels:
        # Удаляем канал из списка
        await remove_log_channel(ctx.channel.id)
        embed = discord.Embed(
            title="✅ Канал удален из логов",
            description=f"Канал {ctx.channel.mention} больше не будет получать логи",
            color=0xff0000,
            timestamp=datetime.now()
        )
    else:
        # Добавляем канал в список
        await add_log_channel(ctx.channel.id)
        embed = discord.Embed(
            title="✅ Канал добавлен в логи",
            description=f"Канал {ctx.channel.mention} теперь будет получать логи",
            color=0x00ff00,
            timestamp=datetime.now()
        )

    # Показываем текущий список каналов
    current_channels = await get_log_channels()
    if current_channels:
        channels_list = "\n".join([f"• <#{cid}>" for cid in current_channels])
        embed.add_field(name="📋 Текущие каналы логов:", value=channels_list, inline=False)
    else:
        embed.add_field(name="📋 Текущие каналы логов:", value="Нет активных каналов", inline=False)

    await ctx.send(embed=embed)


# ========== ФОНТАЯ ПРОВЕРКА МУТОВ ==========
async def check_mutes():
    await bot.wait_until_ready()

    while not bot.is_closed():
        try:
            mutes = await get_mutes()
            current_time = datetime.now()

            for user_id_str, mute_data in list(mutes.items()):
                if mute_data.get('end_time'):
                    end_time = datetime.fromisoformat(mute_data['end_time'])
                    if current_time > end_time:
                        user_id = int(user_id_str)
                        guild_id = mute_data.get('guild_id')

                        if guild_id:
                            guild = bot.get_guild(guild_id)
                            if guild:
                                try:
                                    member = await guild.fetch_member(user_id)
                                    if member and member.timed_out_until:
                                        # Проверяем, не истек ли тайм-аут
                                        if member.timed_out_until and member.timed_out_until < current_time:
                                            await member.timeout(None, reason="Время мута истекло")

                                            # Логирование
                                            log_embed = discord.Embed(
                                                title="⏰ Мут истек",
                                                color=0x00ff00,
                                                timestamp=current_time
                                            )
                                            log_embed.add_field(name="👤 Пользователь",
                                                                value=f"{member.mention} ({member.id})", inline=False)
                                            log_embed.add_field(name="ℹ️ Причина",
                                                                value=mute_data.get('reason', 'Не указана'),
                                                                inline=False)
                                            await send_to_logs(log_embed)
                                except:
                                    continue

                        # Удаляем мут из системы
                        await remove_mute(user_id)

            await asyncio.sleep(60)

        except Exception as e:
            print(f"Ошибка в check_mutes: {e}")
            await asyncio.sleep(60)


# ========== СОБЫТИЯ БОТА ==========
@bot.event
async def on_ready():
    print(f'✅ Бот {bot.user} запущен!')

    # Регистрируем персистентные вьюшки
    bot.add_view(DonateView())
    bot.add_view(CloseDonateView())
    bot.add_view(CloseComplaintView())
    bot.add_view(CloseAppealView())
    bot.add_view(ComplaintView())
    bot.add_view(AppealView())

    # Запускаем проверку мутов
    bot.loop.create_task(check_mutes())

    # Синхронизируем команды
    try:
        synced = await bot.tree.sync()
        print(f"✅ Синхронизировано {len(synced)} команд")
    except Exception as e:
        print(f"❌ Ошибка синхронизации: {e}")


# ========== ЗАПУСК БОТА ==========
if __name__ == "__main__":
    # Создаем файлы если их нет
    for file in [WARNINGS_FILE, MUTES_FILE, LOG_CHANNELS_FILE, DONATE_COUNTER_FILE,
                 COMPLAINT_COUNTER_FILE, APPEAL_COUNTER_FILE]:
        if not os.path.exists(file):
            with open(file, 'w', encoding='utf-8') as f:
                if file == LOG_CHANNELS_FILE:
                    json.dump([], f)
                else:
                    json.dump({}, f)

    bot.run(TOKEN)