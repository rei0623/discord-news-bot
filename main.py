import discord
from discord.ext import tasks, commands
import datetime
import os

# -------------------設定項目-------------------
# ↓ ステップ2でコピーしたIDに書き換えてください
SERVER_ID = 123456789012345678  # あなたのサーバーID
REPORT_CHANNEL_ID = 123456789012345678 # お知らせを投稿するチャンネルID
# ---------------------------------------------

# ReplitのSecretsからBotトークンを読み込む
BOT_TOKEN = os.environ['BOT_TOKEN']

# Botに必要な権限（Intents）を設定
intents = discord.Intents.default()
intents.guilds = True
intents.messages = True # コマンドのために追加

bot = commands.Bot(command_prefix="!", intents=intents)

# 毎日、日本時間朝8時に実行するタスク
@tasks.loop(time=datetime.time(hour=8, minute=0, tzinfo=datetime.timezone(datetime.timedelta(hours=9))))
async def daily_news_summary():
    print("日次ニュース集計タスクを開始します...")
    guild = bot.get_guild(SERVER_ID)
    channel = guild.get_channel(REPORT_CHANNEL_ID)

    if not guild or not channel:
        print("サーバーまたはチャンネルが見つかりません。")
        return

    # 前日の日付範囲を計算 (JST)
    jst = datetime.timezone(datetime.timedelta(hours=9))
    today_jst = datetime.datetime.now(jst).replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_jst = today_jst - datetime.timedelta(days=1)

    # 監査ログから「スレッド作成」のログを取得
    news_headlines = []
    # limitを増やすことでより多くのログを遡れます
    async for entry in guild.audit_logs(limit=1000, after=yesterday_jst, before=today_jst, action=discord.AuditLogAction.thread_create):
        if entry.target:
            news_headlines.append(entry.target.name)

    # 重複を除き、時系列順に並び替え
    unique_headlines = sorted(list(set(news_headlines)), key=lambda x: news_headlines.index(x))
    
    post_count = len(unique_headlines)

    if post_count > 0:
        message = f"### 昨日のニュース更新 ({post_count}件)\n\n"
        for headline in unique_headlines:
            message += f"- {headline}\n"
        
        message += "\n昨日の更新、お疲れ様でした！本日もよろしくお願いします！"
        await channel.send(message)
        print(f"{post_count}件のニュース更新を報告しました。")
    else:
        await channel.send("昨日はニュースの更新がありませんでした。")
        print("ニュースの更新はありませんでした。")

# 動作テスト用のコマンド
@bot.command()
async def testsummary(ctx):
    if ctx.author.guild_permissions.administrator:
        await ctx.send("テスト実行を開始します。昨日のニュースを要約中...")
        await daily_news_summary()
    else:
        await ctx.send("このコマンドは管理者のみが実行できます。")

@bot.event
async def on_ready():
    print(f'{bot.user} としてログインしました。')
    if not daily_news_summary.is_running():
        daily_news_summary.start()

# Botを実行
bot.run(BOT_TOKEN)
