# Site Monitor → LLM Summary → Notion Auto-Save

指定URLのコンテンツを定期取得し、Claude / Gemini で要約してNotionに自動保存するPythonボット。

## 効果
Webリサーチ 手作業3時間/週 → 自動5分（96%削減）

## 機能
- 静的/動的サイト対応（requests + Playwright）
- スケジュール実行（Windows Task Scheduler / cron）
- Claude claude-sonnet-4-6 または Gemini gemini-2.5-flash で本文を日本語要約
- Notion Database に自動保存（タイトル・URL・要約・日時・タグ）
- エラー時リトライ（最大3回）+ Slack通知

## セットアップ

```bash
pip install -r requirements.txt