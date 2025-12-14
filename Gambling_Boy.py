import discord
from discord.ext import commands
from discord import app_commands
import random
import json
import os

# ---------- CONFIG ----------
DATA_FILE = "players.json"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

players = {}

# ---------- DATA FUNCTIONS ----------
def load_data():
    global players
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            players = json.load(f)
            players = {int(k): v for k, v in players.items()}
    else:
        players = {}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(players, f, indent=4)

def registered(user_id):
    return user_id in players

# ---------- READY ----------
@bot.event
async def on_ready():
    load_data()
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")

# ---------- COMMANDS ----------
@bot.tree.command(name="register", description="Register to play")
async def register(interaction: discord.Interaction):
    uid = interaction.user.id
    if registered(uid):
        await interaction.response.send_message("❌ You are already registered.")
        return

    players[uid] = {
        "name": interaction.user.name,
        "money": 1000,
        "rebirth": 0,
        "chance": 50
    }
    save_data()
    await interaction.response.send_message("✅ Registered! Starting money: 1000")

@bot.tree.command(name="gamble", description="Gamble money (changing chance)")
async def gamble(interaction: discord.Interaction, amount: int):
    uid = interaction.user.id
    if not registered(uid):
        await interaction.response.send_message("❌ Use /register first.")
        return

    p = players[uid]
    if amount <= 0 or amount > p["money"]:
        await interaction.response.send_message("❌ Invalid amount.")
        return

    roll = random.randint(1, 100)
    multiplier = 2 ** p["rebirth"]

    if roll <= p["chance"]:
        win = amount * multiplier
        p["money"] += win
        p["chance"] = max(5, p["chance"] - 5)
        result = f"🎉 You WON {win}!"
    else:
        p["money"] -= amount
        p["chance"] = min(95, p["chance"] + 5)
        result = f"💀 You LOST {amount}!"

    save_data()
    await interaction.response.send_message(result)

@bot.tree.command(name="coinflip", description="50/50 coin flip")
async def coinflip(interaction: discord.Interaction, amount: int):
    uid = interaction.user.id
    if not registered(uid):
        await interaction.response.send_message("❌ Use /register first.")
        return

    p = players[uid]
    if amount <= 0 or amount > p["money"]:
        await interaction.response.send_message("❌ Invalid amount.")
        return

    multiplier = 2 ** p["rebirth"]

    if random.choice([True, False]):
        win = amount * multiplier
        p["money"] += win
        result = f"🪙 You WON {win}!"
    else:
        p["money"] -= amount
        result = f"🪙 You LOST {amount}!"

    save_data()
    await interaction.response.send_message(result)

@bot.tree.command(name="character", description="View your stats")
async def character(interaction: discord.Interaction):
    uid = interaction.user.id
    if not registered(uid):
        await interaction.response.send_message("❌ Use /register first.")
        return

    p = players[uid]
    await interaction.response.send_message(
        f"👤 {p['name']}\n💰 Money: {p['money']}\n🔁 Rebirths: {p['rebirth']}\n🎯 Chance: {p['chance']}%"
    )

@bot.tree.command(name="list", description="List all players")
async def list_players(interaction: discord.Interaction):
    if not players:
        await interaction.response.send_message("No players yet.")
        return

    msg = ""
    for p in players.values():
        msg += f"{p['name']} | 💰 {p['money']} | 🔁 {p['rebirth']}\n"

    await interaction.response.send_message(msg)

@bot.tree.command(name="donate", description="Donate money")
async def donate(interaction: discord.Interaction, player: discord.Member, amount: int):
    uid = interaction.user.id
    tid = player.id

    if not registered(uid) or not registered(tid):
        await interaction.response.send_message("❌ Both players must be registered.")
        return

    if amount <= 0 or amount > players[uid]["money"]:
        await interaction.response.send_message("❌ Invalid amount.")
        return

    players[uid]["money"] -= amount
    players[tid]["money"] += amount
    save_data()

    await interaction.response.send_message("💝 Donation successful.")

@bot.tree.command(name="rebirth", description="Reset money for bonus")
async def rebirth(interaction: discord.Interaction):
    uid = interaction.user.id
    if not registered(uid):
        await interaction.response.send_message("❌ Use /register first.")
        return

    p = players[uid]
    cost = 50000 * (p["rebirth"] + 1)

    if p["money"] < cost:
        await interaction.response.send_message(f"❌ You need {cost} money.")
        return

    p["money"] = 0
    p["rebirth"] += 1
    save_data()

    await interaction.response.send_message(f"🔥 Rebirth complete! Total rebirths: {p['rebirth']}")

@bot.tree.command(name="help", description="Show commands")
async def help_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(
        "/register\n"
        "/gamble [amount]\n"
        "/coinflip [amount]\n"
        "/character\n"
        "/list\n"
        "/donate [player] [amount]\n"
        "/rebirth\n"
        "/help"
    )

# ---------- RUN ----------
import os

bot.run(os.getenv("DISCORD_TOKEN"))
