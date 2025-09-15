#!/usr/bin/env python3
"""
Redmine MCP Server - モジュール実行エントリーポイント

このファイルは `python -m redmine_mcp_server` コマンドでモジュールを実行するためのエントリーポイントです。
コマンドライン引数の処理、環境変数の読み込み、サーバーの起動とシャットダウンを管理します。
"""

import argparse
import asyncio
import logging
import os
import signal
import sys
from typing import Optional

from .server import main as server_main
from .config import get_config, RedmineConfig


logger = logging.getLogger(__name__)


def parse_arguments() -> argparse.Namespace:
    """
    コマンドライン引数を解析します。
    
    Returns:
        argparse.Namespace: 解析された引数
    """
    parser = argparse.ArgumentParser(
        description="Redmine MCP Server - Model Context Protocol server for Redmine integration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Environment Variables:
  REDMINE_URL          Redmine server URL (required)
  REDMINE_API_KEY      Redmine API key (required)
  REDMINE_TIMEOUT      API request timeout in seconds (default: 30)
  REDMINE_DEFAULT_PROJECT  Default project identifier (optional)
  LOG_LEVEL            Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL (default: INFO)

Examples:
  python -m redmine_mcp_server
  python -m redmine_mcp_server --log-level DEBUG
  python -m redmine_mcp_server --validate-only
        """
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set logging level (overrides LOG_LEVEL environment variable)"
    )
    
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate configuration and connection, then exit"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="redmine-mcp-server 0.1.0"
    )
    
    return parser.parse_args()


def setup_signal_handlers():
    """
    シグナルハンドラーを設定してグレースフルシャットダウンを実現します。
    """
    def signal_handler(signum, frame):
        """シグナルハンドラー"""
        signal_name = signal.Signals(signum).name
        logger.info(f"Received {signal_name}, initiating graceful shutdown...")
        # asyncio.get_event_loop().stop() は非推奨なので、
        # 代わりにKeyboardInterruptを発生させてメインループで処理する
        raise KeyboardInterrupt()
    
    # SIGINT (Ctrl+C) と SIGTERM のハンドラーを設定
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def validate_environment() -> bool:
    """
    環境変数と設定を検証します。
    
    Returns:
        bool: 検証が成功した場合True
    """
    try:
        config = get_config()
        logger.info("Configuration validation successful")
        logger.info(f"Redmine URL: {config.url}")
        logger.info(f"Log level: {config.log_level}")
        logger.info(f"Timeout: {config.timeout}s")
        
        if config.default_project:
            logger.info(f"Default project: {config.default_project}")
        
        return True
        
    except ValueError as e:
        logger.error(f"Configuration validation failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during configuration validation: {e}")
        return False


async def main() -> None:
    """
    MCPサーバーのメインエントリーポイント
    
    コマンドライン引数を処理し、環境変数を読み込み、サーバーを起動します。
    """
    # コマンドライン引数を解析
    args = parse_arguments()
    
    # ログレベルを設定（コマンドライン引数が優先）
    if args.log_level:
        os.environ["LOG_LEVEL"] = args.log_level
    
    # 基本的なログ設定（詳細な設定はserver.pyで行われる）
    log_level = args.log_level or os.getenv("LOG_LEVEL", "INFO")
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    logger.info("Starting Redmine MCP Server module")
    logger.debug(f"Command line arguments: {vars(args)}")
    
    # 環境変数と設定を検証
    if not validate_environment():
        logger.error("Environment validation failed. Please check your configuration.")
        sys.exit(1)
    
    # 検証のみモードの場合はここで終了
    if args.validate_only:
        logger.info("Configuration validation completed successfully")
        logger.info("Use without --validate-only to start the server")
        return
    
    # シグナルハンドラーを設定
    setup_signal_handlers()
    
    try:
        logger.info("Initializing MCP server...")
        
        # サーバーを起動（server.pyのmain関数を呼び出し）
        await server_main()
        
    except KeyboardInterrupt:
        logger.info("Shutdown signal received, stopping server...")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("Redmine MCP Server shutdown complete")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # KeyboardInterruptが既にmain()内で処理されている場合の追加処理
        print("\nServer stopped by user", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        sys.exit(1)