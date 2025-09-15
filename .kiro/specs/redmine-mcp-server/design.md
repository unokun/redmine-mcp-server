# 設計文書

## 概要

Redmine MCP サーバーは、Model Context Protocol (MCP) を使用してAIアシスタントがRedmineシステムと連携するためのPythonベースのサーバーです。このサーバーは、Redmine REST APIを通じてチケット管理、プロジェクト操作、ユーザー管理、作業時間記録などの機能を提供します。

## アーキテクチャ

### 全体構成

```mermaid
graph TB
    A[AIアシスタント] --> B[MCP Client]
    B --> C[MCP Server]
    C --> D[Redmine API Client]
    D --> E[Redmine Server]
    
    C --> F[エラーハンドリング]
    C --> G[データ変換]
```

### レイヤー構成

1. **MCP インターフェース層**: MCP プロトコルの実装とツール定義
2. **ビジネスロジック層**: Redmine操作の実装とデータ処理
3. **API クライント層**: Redmine REST API との通信
4. **設定管理層**: 接続設定とAPIキー管理

## プロジェクト構造

```
redmine-mcp-server/
├── pyproject.toml
├── README.md
├── redmine_mcp_server/
│   ├── __init__.py
│   ├── __main__.py          # モジュール実行エントリーポイント
│   ├── server.py            # MCPサーバーコア
│   ├── redmine_client.py    # Redmine APIクライアント
│   ├── config.py            # 設定管理
│   ├── models.py            # データモデル
│   └── tools/               # MCPツール実装
│       ├── __init__.py
│       ├── issues.py        # チケット関連ツール
│       ├── projects.py      # プロジェクト関連ツール
│       ├── users.py         # ユーザー関連ツール
│       └── time_entries.py  # 作業時間関連ツール
└── tests/
    ├── __init__.py
    ├── test_server.py
    ├── test_redmine_client.py
    └── test_tools/
```

## コンポーネントと インターフェース

### 1. モジュールエントリーポイント (`__main__.py`)

`python -m redmine_mcp_server`コマンドで実行されるメインエントリーポイント

**主要機能:**
- コマンドライン引数の処理
- 環境変数の読み込み
- MCPサーバーの起動

### 2. MCPサーバーコア (`server.py`)

MCPサーバーの実装とツール登録を担当

**主要機能:**
- MCP サーバーの初期化
- ツールの登録と管理
- リクエストルーティング

### 3. Redmine APIクライアント (`redmine_client.py`)

Python-RedmineライブラリによるRedmine APIとの通信を担当

**主要メソッド:**
- `validate_connection(url, api_key)`: サーバー接続テスト
- `get_issues(filters)`: チケット一覧取得
- `get_issue(issue_id)`: 特定チケット取得
- `create_issue(project_id, subject, description, **kwargs)`: チケット作成
- `update_issue(issue_id, **kwargs)`: チケット更新
- `get_projects()`: プロジェクト一覧取得
- `search_users(query)`: ユーザー検索
- `create_time_entry(**kwargs)`: 作業時間エントリ作成
- `get_time_entries(filters)`: 作業時間エントリ取得

**実装詳細:**
- `python-redmine`ライブラリを使用してRedmine APIとの通信を簡素化
- RESTful APIの直接呼び出しではなく、ライブラリのオブジェクト指向インターフェースを活用

### 4. MCPツール実装 (`tools/`)

各Redmine操作に対応するMCPツールの実装

**ツール一覧:**
- `list_issues`: チケット一覧取得
- `get_issue`: 特定チケット詳細取得
- `create_issue`: 新規チケット作成
- `update_issue`: チケット更新
- `list_projects`: プロジェクト一覧取得
- `search_users`: ユーザー検索
- `create_time_entry`: 作業時間エントリ作成
- `list_time_entries`: 作業時間エントリ一覧取得

### 5. 設定管理 (`config.py`)

サーバー設定とRedmine接続情報の管理

**設定項目:**
- Redmine サーバーURL
- API キー
- デフォルトプロジェクト
- タイムアウト設定

### 6. データモデル (`models.py`)

Redmineデータ構造の定義とバリデーション

**主要モデル:**
- `Issue`: チケット情報
- `Project`: プロジェクト情報
- `User`: ユーザー情報
- `TimeEntry`: 作業時間エントリ

## データモデル

### Issue (チケット)

```python
@dataclass
class Issue:
    id: int
    subject: str
    description: str
    project: Project
    status: dict
    priority: dict
    assignee: Optional[User]
    created_on: datetime
    updated_on: datetime
    due_date: Optional[date]
```

### Project (プロジェクト)

```python
@dataclass
class Project:
    id: int
    name: str
    identifier: str
    description: str
    status: int
    created_on: datetime
```

### User (ユーザー)

```python
@dataclass
class User:
    id: int
    login: str
    firstname: str
    lastname: str
    mail: str
```

### TimeEntry (作業時間エントリ)

```python
@dataclass
class TimeEntry:
    id: int
    issue: Optional[Issue]
    project: Project
    user: User
    activity: dict
    hours: float
    comments: str
    spent_on: date
```

## エラーハンドリング

### エラー分類

1. **APIキーエラー**: 無効なAPIキーまたはサーバーアクセス不可
2. **権限エラー**: リソースへのアクセス権限不足
3. **バリデーションエラー**: 不正な入力パラメータ
4. **ネットワークエラー**: Redmineサーバーとの通信エラー
5. **データエラー**: 存在しないリソースへのアクセス

### エラーレスポンス形式

```python
{
    "error": {
        "type": "APIKeyError",
        "message": "Invalid API key",
        "details": "The provided API key is not valid for this Redmine server"
    }
}
```

### リトライ戦略

- ネットワークエラー: 指数バックオフで最大3回リトライ
- レート制限: 適切な待機時間後にリトライ
- APIキーエラー: リトライしない（即座に失敗）

## テスト戦略

### 単体テスト

1. **Redmine APIクライアント**: モックサーバーを使用したAPI通信テスト
2. **MCPツール**: 各ツールの入力バリデーションと出力形式テスト
3. **データモデル**: シリアライゼーション/デシリアライゼーションテスト

### 統合テスト

1. **MCP プロトコル**: 実際のMCPクライアントとの通信テスト
2. **Redmine 連携**: テスト用Redmineサーバーとの実際の連携テスト

### テストデータ

- テスト用Redmineサーバーまたはモックサーバーの使用
- 各種エラーケースのシミュレーション
- パフォーマンステスト用の大量データ

## セキュリティ考慮事項

### APIアクセス制御

1. **APIキー管理**: 環境変数での安全な保存
2. **HTTPS通信**: Redmine APIとの通信は必ずHTTPS使用
3. **入力検証**: すべてのユーザー入力の適切なバリデーション

### データ保護

1. **ログ出力**: APIキーや機密情報のログ出力を避ける
2. **メモリ管理**: 機密情報の適切なクリア
3. **エラーメッセージ**: 機密情報を含まないエラーメッセージ

## パフォーマンス最適化

### キャッシュ戦略

1. **プロジェクト情報**: 頻繁に変更されないプロジェクト情報のキャッシュ
2. **ユーザー情報**: ユーザー検索結果の一時キャッシュ
3. **設定情報**: サーバー設定の適切なキャッシュ

### API呼び出し最適化

1. **バッチ処理**: 可能な場合は複数の操作をまとめて実行
2. **フィールド選択**: 必要なフィールドのみを取得
3. **ページネーション**: 大量データの効率的な取得

## 開発環境セットアップ

### Python仮想環境

uvを使用してPython仮想環境を作成・管理します：

```bash
# uvのインストール（必要に応じて）
curl -LsSf https://astral.sh/uv/install.sh | sh

# プロジェクト初期化
uv init redmine-mcp-server
cd redmine-mcp-server

# Python仮想環境の作成（uvが自動で作成）
# 仮想環境は.venv/に作成される
```

## 依存関係

### 必須ライブラリ

- `mcp`: Python用Model Context Protocol SDK
- `python-redmine`: Python用Redmineライブラリ
- `pydantic`: データバリデーション
- `python-dateutil`: 日付処理
- `typing-extensions`: 型ヒント拡張

### 開発・テスト用ライブラリ

- `pytest`: テストフレームワーク
- `pytest-asyncio`: 非同期テスト
- `black`: コードフォーマッター
- `mypy`: 型チェック

### パッケージ管理

uvを使用した依存関係管理：

```bash
# 必須パッケージのインストール
uv add mcp python-redmine pydantic python-dateutil typing-extensions

# 開発用パッケージのインストール
uv add --dev pytest pytest-asyncio black mypy
```

## 設定例

### MCP設定 (mcp.json)

MCPサーバーは単純な設定で動作します。ディレクトリ設定やSDK、ライブラリの個別設定は不要です：

```json
{
  "mcpServers": {
    "redmine": {
      "command": "uv",
      "args": ["run", "python", "-m", "redmine_mcp_server"],
      "env": {
        "REDMINE_URL": "https://redmine.example.com",
        "REDMINE_API_KEY": "your-api-key-here"
      }
    }
  }
}
```

**設定のポイント:**
- `uv run`を使用してプロジェクトの仮想環境内でサーバーを実行
- 環境変数でRedmine接続情報を設定
- 追加のディレクトリパスやライブラリ設定は不要

### 環境変数

- `REDMINE_URL`: RedmineサーバーのURL
- `REDMINE_API_KEY`: Redmine APIキー
- `REDMINE_TIMEOUT`: APIタイムアウト（秒）
- `LOG_LEVEL`: ログレベル（DEBUG, INFO, WARNING, ERROR）
#
# モジュール実行の仕組み

### __main__.py の実装

`python -m redmine_mcp_server`コマンドでモジュールが実行されるように、`__main__.py`ファイルを実装：

```python
#!/usr/bin/env python3
"""
Redmine MCP Server - モジュール実行エントリーポイント
"""

import asyncio
import sys
from .server import main

if __name__ == "__main__":
    asyncio.run(main())
```

### pyproject.toml の設定

uvプロジェクトの設定ファイルで、モジュールとして実行可能にする：

```toml
[project]
name = "redmine-mcp-server"
version = "0.1.0"
description = "MCP Server for Redmine integration"
dependencies = [
    "mcp",
    "python-redmine",
    "pydantic",
    "python-dateutil",
    "typing-extensions"
]

[project.scripts]
redmine-mcp-server = "redmine_mcp_server.__main__:main"
```

### 実行方法

1. **モジュールとして実行**: `uv run python -m redmine_mcp_server`
2. **スクリプトとして実行**: `uv run redmine-mcp-server`（pyproject.tomlのscripts設定による）

両方の実行方法をサポートすることで、MCP設定の柔軟性を確保します。