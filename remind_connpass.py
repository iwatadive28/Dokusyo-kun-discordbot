import requests
from datetime import datetime, timedelta
import pytz
import os
import discord
import asyncio
from dotenv import load_dotenv
from dateutil import parser
import google.generativeai as genai  # ← 追加

load_dotenv()

DISCORD_TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID_REMIND"])
CONNPASS_API_KEY = os.environ["CONNPASS_API_KEY"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]  # ← 追加

genai.configure(api_key=GEMINI_API_KEY)  # ← 追加

# 一言紹介文を生成（Gemini使用）
def generate_summary(event):
    title = event.get("title", "")
    description = event.get("description", "")
    started_at = event.get("started_at", "")

    prompt = f"""
以下はイベントのタイトルと説明です。
- タイトル: {title}
- 説明: {description}
- 日時: {started_at}（JST）

このイベントについて、参加を促すような「やわらかく親しみやすい一言紹介文」を日本語で1つ作ってください（100文字以内、敬体、句点あり）。文章はひとつにまとめてください。

・提案型で始め、読書のハードルを下げる表現や利点、楽しさ、参加しやすさを盛り込んでください。
・テンプレートのようにならず、毎回少しずつ表現が違うようにしてください。
・例示されている「提案モデル（提案→問題回避→目的志向→簡単でしょ？）」を意識して構成しても構いませんが、それを説明する必要はありません。
- はじめに「（いつ）に『{title}』やります！」というリード文を入れてください。

【例文（あくまで参考）】
例：📚 明日も「{event['title']}」やります！
    
    読書の時間を共有しませんか？ジャンル不問ですし、ほかの人の面白そうな本と出合えるかもしれません。気軽にご参加ください～！
   
一言紹介文を以下に出力してください：
"""
    try:
        model = genai.GenerativeModel(model_name="models/gemini-1.5-flash")
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[ERROR] Gemini API エラー: {e}")
        return "ぜひご参加ください！"

# JSTの明日の日付（年・月・日）
def get_tomorrow_jst():
    jst = pytz.timezone("Asia/Tokyo")
    now_jst = datetime.now(jst)
    tomorrow = now_jst + timedelta(days=1)
    return tomorrow.date()

# connpass v2 APIから「明日」の読書会イベントを取得
def fetch_upcoming_reading_events(debug=False):
    url = "https://connpass.com/api/v2/events/?subdomain=challenge-club&count=10&order=2"
    headers = {
        "X-API-Key": CONNPASS_API_KEY,
        "User-Agent": "dokusyo-kun-bot/0.1 (+https://github.com/iwatadive28/Dokusyo-kun-discordbot)"
    }

    response = requests.get(url, headers=headers)

    if debug:
        print(f"[DEBUG] API status code: {response.status_code}")
        print(f"[DEBUG] API response text: {response.text[:300]}...")

    try:
        data = response.json()
    except Exception as e:
        print(f"[ERROR] JSON decode failed: {e}")
        return []

    tomorrow = get_tomorrow_jst()
    events = []
    for ev in data.get("events", []):
        if "読書会" in ev.get("title", ""):
            try:
                start_time = parser.isoparse(ev["started_at"])
                if start_time.date() == tomorrow:
                    events.append(ev)
            except Exception as e:
                print(f"[WARN] 日付変換エラー: {e}")
                continue

    if debug:
        print(f"[DEBUG] 該当イベント数: {len(events)}")

    return events

# 1週間以内の読書会イベントを取得
def fetch_reading_events_next_week(debug=False):
    url = "https://connpass.com/api/v2/events/?subdomain=challenge-club&count=20&order=2"
    headers = {
        "X-API-Key": CONNPASS_API_KEY,
        "User-Agent": "dokusyo-kun-bot/0.1 (+https://github.com/iwatadive28/Dokusyo-kun-discordbot)"
    }

    response = requests.get(url, headers=headers)

    if debug:
        print(f"[DEBUG] API status code: {response.status_code}")
        print(f"[DEBUG] API response text: {response.text[:300]}...")

    try:
        data = response.json()
    except Exception as e:
        print(f"[ERROR] JSON decode failed: {e}")
        return []
    
    if data.get("events"):
        print("[DEBUG] 先頭イベントのキー一覧:")
        print(data["events"][0].keys())
        print("[DEBUG] 先頭イベントの中身:")
        print(data["events"][0])

    today = datetime.now(pytz.timezone("Asia/Tokyo")).date()
    week_later = today + timedelta(days=7)

    events = []
    for ev in data.get("events", []):
        if "読書会" in ev.get("title", ""):
            try:
                start_time = parser.isoparse(ev["started_at"])
                start_date = start_time.date()
                if today <= start_date <= week_later:
                    events.append(ev)
            except Exception as e:
                print(f"[WARN] 日付変換エラー: {e}")
                continue

    if debug:
        print(f"[DEBUG] 今後1週間の読書会イベント数: {len(events)}")
        for e in events:
            print(f"- {e['title']} @ {e['started_at']} → {e['url']}")

    return events

# 汎用的な読書会イベント取得(days日以内)
def fetch_reading_events(days=7, debug=False):
    url = "https://connpass.com/api/v2/events/?subdomain=challenge-club&count=50&order=2"
    headers = {
        "X-API-Key": CONNPASS_API_KEY,
        "User-Agent": "dokusyo-kun-bot/0.1 (+https://github.com/iwatadive28/Dokusyo-kun-discordbot)"
    }
    response = requests.get(url, headers=headers)
    if debug:
        print(f"[DEBUG] API status code: {response.status_code}")
        print(f"[DEBUG] API response text: {response.text[:300]}...")
    try:
        data = response.json()
    except Exception as e:
        print(f"[ERROR] JSON decode failed: {e}")
        return []
    today = datetime.now(pytz.timezone("Asia/Tokyo")).date()
    limit_date = today + timedelta(days=days)
    events = []
    for ev in data.get("events", []):
        if "読書会" in ev.get("title", ""):
            try:
                start_time = parser.isoparse(ev["started_at"])
                start_date = start_time.date()
                if today <= start_date <= limit_date:
                    events.append(ev)
            except Exception as e:
                print(f"[WARN] 日付変換エラー: {e}")
                continue
    if debug:
        print(f"[DEBUG] 今後{days}日以内の読書会イベント数: {len(events)}")
    return events

# Discordに投稿

# Discordに投稿
async def post_to_discord(event):
    client = discord.Client(intents=discord.Intents.default())

    @client.event
    async def on_ready():
        print(f"[INFO] Discord bot logged in as {client.user}")
        channel = client.get_channel(CHANNEL_ID)
        if channel:
            summary = generate_summary(event)
            msg = f"""{summary}

{event['url']}"""
            await channel.send(msg)
            print(f"[INFO] メッセージを送信しました: {event['title']}")
        else:
            print("[ERROR] チャンネルが見つかりませんでした。")
        await client.close()

    await client.start(DISCORD_TOKEN)

# Lambda用
def lambda_handler(event, context):
    days = event.get("days", 7)
    events = fetch_reading_events(days)
    if events:
        asyncio.run(post_to_discord(events[0]))
        return {
            "statusCode": 200,
            "body": f"Sent reminder for {len(events)} events within {days} days"
        }
    else:
        print(f"該当する読書会イベントは見つかりませんでした (within {days} days)。")
        return {
            "statusCode": 200,
            "body": f"No events found within {days} days"
        }

# ローカル確認用
def main():
    print("[INFO] connpass API v2（subdomain=challenge-club）から取得中...")
    events = fetch_reading_events_next_week(debug=True)
    if events:
        print(f"[INFO] Discordに送信するイベント: {events[0]['title']}")
        asyncio.run(post_to_discord(events[0]))
    else:
        print("[INFO] 今後1週間の『読書会』イベントは見つかりませんでした。")

if __name__ == "__main__":
    main()
