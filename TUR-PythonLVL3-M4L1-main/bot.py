import discord
from discord.ext import commands, tasks
from logic import DatabaseManager, hide_img
from config import TOKEN, DATABASE
import os

intents = discord.Intents.default()
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

manager = DatabaseManager(DATABASE)
manager.create_tables()

# =========================
# KULLANICI KAYDI
# =========================

@bot.command()
async def start(ctx):

    user_id = ctx.author.id

    if user_id in manager.get_users():

        await ctx.send("Zaten kayıtlısınız!")

    else:

        manager.add_user(user_id, ctx.author.name)

        await ctx.send(
            """Merhaba! Hoş geldiniz!

Başarılı bir şekilde kaydoldunuz!

Her dakika yeni resimler alacaksınız ve bunları elde etme şansınız olacak!

Bunu yapmak için “Al!” butonuna tıklamanız gerekiyor!

Sadece “Al!” butonuna tıklayan ilk üç kullanıcı resmi alacaktır! =)
"""
        )

# =========================
# RESİM GÖNDERME LOOP
# =========================

@tasks.loop(minutes=1)
async def send_message():

    users = manager.get_users()

    # TEK RESİM SEÇ
    prize_id, img = manager.get_random_prize()[:2]

    # GİZLİ RESİM OLUŞTUR
    hide_img(img)

    hidden_path = os.path.join('hidden_img', img)

    # HERKESE AYNI RESMİ GÖNDER
    for user_id in users:

        try:

            user = await bot.fetch_user(user_id)

            if user:
                await send_image(user, hidden_path, prize_id)

        except discord.Forbidden:

            print(f"{user_id} kullanıcısının DM'i kapalı.")

        except Exception as e:

            print(e)

    # RESMİ KULLANILDI İŞARETLE
    manager.mark_prize_used(prize_id)

# =========================
# RESİM GÖNDER
# =========================

async def send_image(user, image_path, prize_id):

    with open(image_path, 'rb') as img:

        file = discord.File(img)

        button = discord.ui.Button(
            label="Al!",
            custom_id=str(prize_id),
            style=discord.ButtonStyle.green
        )

        view = discord.ui.View(timeout=None)

        view.add_item(button)

        await user.send(
            content="🎁 Yeni gizli resim!",
            file=file,
            view=view
        )

# =========================
# BUTTON EVENT
# =========================

@bot.event
async def on_interaction(interaction):

    if interaction.type == discord.InteractionType.component:

        custom_id = interaction.data.get('custom_id')

        if not custom_id:
            return

        user_id = interaction.user.id

        img = manager.get_prize_img(custom_id)

        # İLK 3 KİŞİ KAZANIR
        if manager.add_winner(user_id, custom_id):

            with open(f'img/{img}', 'rb') as photo:

                file = discord.File(photo)

                await interaction.response.send_message(
                    file=file,
                    content="🎉 Tebrikler, resmi aldınız!"
                )

        else:

            await interaction.response.send_message(
                content="❌ Maalesef, bu resmi bir başkası çoktan aldı...",
                ephemeral=True
            )
# Derecelendirme komutu.
@bot.command()
async def rating(ctx):
    res = manager.get_rating()
    res = [f'| @{x[0]:<11} | {x[1]:<11}|\n{"_"*26}' for x in res]
    res = '\n'.join(res)
    res = f'|USER_NAME    |COUNT_PRIZE|\n{"_"*26}\n' + res
    await ctx.send(f"\n{res}\n")


@bot.event
async def on_interaction(interaction):
    if interaction.type == discord.InteractionType.component:
        custom_id = interaction.data['custom_id']
        user_id = interaction.user.id

        if manager.get_winners_count(custom_id) < 3:
            res = manager.add_winner(user_id, custom_id)
            if res:
                img = manager.get_prize_img(custom_id)
                with open(f'img/{img}', 'rb') as photo:
                    file = discord.File(photo)
                    await interaction.response.send_message(file=file, content="Tebrikler, resmi aldınız!")
            else:
                await interaction.response.send_message(content="Bu resme zaten sahipsiniz!", ephemeral=True)
        else:
            await interaction.response.send_message(content="Maalesef, bu resmi bir başkası çoktan aldı...", ephemeral=True)
# =========================
# READY
# =========================

@bot.event
async def on_ready():

    print(f'{bot.user} olarak giriş yapıldı!')

    if not send_message.is_running():
        send_message.start()

# =========================
# BOT ÇALIŞTIR
# =========================

bot.run(TOKEN)