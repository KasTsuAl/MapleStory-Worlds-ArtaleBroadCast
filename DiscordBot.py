import discord

DISCORD_TOKEN = "你的token" 
CHANNEL_ID = 123456789 #頻道ID

intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    print(f"✅ 已登入 Discord：{bot.user}")
    # 當 bot 準備好後，啟動訊息發送器
    # message_queue 是在 GetMsg.py 中被建立並附加到 bot 物件上的
    bot.loop.create_task(discord_sender(bot))

async def discord_sender(bot_instance):
    await bot_instance.wait_until_ready()
    channel = bot_instance.get_channel(CHANNEL_ID)
    if not channel:
        print(f"❌ 找不到頻道 ID: {CHANNEL_ID}")
        return

    # 從 bot 實例中獲取 message_queue
    queue = bot_instance.message_queue
    while True:
        try:
            msg = await queue.get()
            if channel:
                await channel.send(msg)
            queue.task_done()
        except Exception as e:
            print(f"發送 Discord 訊息時發生錯誤: {e}")

# <<< 修改：將發送邏輯簡化，直接接收 bot 實例和訊息
def send_to_discord(bot_instance, msg: str):
    # 使用 bot 自己的 event loop 來安全地將訊息放入佇列
    bot_instance.loop.call_soon_threadsafe(bot_instance.message_queue.put_nowait, msg)