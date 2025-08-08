# ローカルテスト手順

1. 環境変数の準備  
   プロジェクトルートに `.env` を置き、以下を設定してください。  
   ```
   DISCORD_BOT_TOKEN=あなたのDiscord Botトークン
   DISCORD_CHANNEL_ID_TEST=テスト用チャンネルID
   CONNPASS_API_KEY=あなたのConnpass APIキー
   GEMINI_API_KEY=あなたのGemini APIキー
   ```

2. 仮想環境の作成・アクティベート  
   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. 依存ライブラリのインストール  
   ```
   pip install -r requirements.txt
   ```

4. remind_connpass.py の動作確認  
   ```
   python remind_connpass.py
   ```  
   - `main()` が実行され、テスト用チャンネルに1週間以内の読書会イベントを送信します。

5. greet_lambda.py の動作確認  
   プロジェクトルートに `test_greet.py` を作成し、以下を記述:
   ```python
   from dotenv import load_dotenv
   load_dotenv()

   from greet_lambda import lambda_handler

   # day_before モード（3日以内のリマインド）
   resp = lambda_handler({"mode":"day_before","days":3}, None)
   print(resp)

   # 通常モード
   resp = lambda_handler({"mode":"start_notice"}, None)
   print(resp)
   ```
   実行:
   ```
   python test_greet.py
   ```
   - day_before → `remind_connpass` 経由でDiscord送信  
   - start_notice など → `send_message` 経由でDiscord送信  
   - 標準出力にハンドラ戻り値が表示されます。