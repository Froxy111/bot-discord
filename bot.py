import json
import os
from dotenv import load_dotenv
import discord
from discord.ext import commands

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = 1543647704650088608
TOP_ROLE_IDS = [
    1585335151364411422,
    1585329942432841788,
    1585332504842338395,
]
DATA_FILE = "counts.json"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def load_counts() -> dict[str, int]:
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_counts(data: dict[str, int]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


async def sync_podium(guild: discord.Guild) -> None:
    counts = load_counts()
    ranking = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    top_ids = [int(uid) for uid, _ in ranking[: len(TOP_ROLE_IDS)]]

    roles = [guild.get_role(rid) for rid in TOP_ROLE_IDS]
    if any(r is None for r in roles):
        return

    for role in roles:
        for member in list(role.members):
            if member.id not in top_ids:
                await member.remove_roles(role, reason="PodiumBot Top 3 sync")

    for idx, uid in enumerate(top_ids):
        member = guild.get_member(uid) or await guild.fetch_member(uid)
        target_role = roles[idx]
        for r in roles:
            if r != target_role and r in member.roles:
                await member.remove_roles(r, reason="PodiumBot rank change")
        if target_role not in member.roles:
            await member.add_roles(target_role, reason="PodiumBot Top 3 sync")


@bot.event
async def on_ready() -> None:
    print(f"Connecté en tant que {bot.user}")
    for guild in bot.guilds:
        await sync_podium(guild)


@bot.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    if message.channel.id == CHANNEL_ID:
        counts = load_counts()
        uid = str(message.author.id)
        counts[uid] = counts.get(uid, 0) + 1
        save_counts(counts)
        await sync_podium(message.guild)
    await bot.process_commands(message)


bot.run(TOKEN)