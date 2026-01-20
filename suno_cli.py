#!/usr/bin/env python3
"""
Suno Stealth Automation CLI
Command-line interface for Suno.com automation
"""

import asyncio
import argparse
import sys
from pathlib import Path

from suno_stealth import Config, SunoAutomation, StealthBrowser
from suno_stealth.config import setup_logging


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Stealth Playwright automation for Suno.com",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate a single song
  python suno_cli.py generate --prompt "A catchy pop song about summer"

  # Generate with lyrics
  python suno_cli.py generate --prompt "Rock song" --lyrics "Verse 1: Summer days..."

  # Batch generate from file
  python suno_cli.py batch --prompts-file prompts.txt

  # Login to account
  python suno_cli.py login --email user@example.com --password secret123

  # Create default config
  python suno_cli.py init-config
        """
    )

    # Global options
    parser.add_argument(
        "--config",
        "-c",
        type=str,
        default="config.yaml",
        help="Path to configuration file (default: config.yaml)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Init config command
    init_parser = subparsers.add_parser(
        "init-config",
        help="Create default configuration file",
    )

    # Login command
    login_parser = subparsers.add_parser(
        "login",
        help="Login to Suno account",
    )
    login_parser.add_argument(
        "--email",
        "-e",
        type=str,
        help="Email address",
    )
    login_parser.add_argument(
        "--password",
        "-p",
        type=str,
        help="Password",
    )
    login_parser.add_argument(
        "--google",
        action="store_true",
        help="Use Google OAuth for login",
    )

    # Generate command
    generate_parser = subparsers.add_parser(
        "generate",
        help="Generate a single song",
    )
    generate_parser.add_argument(
        "--prompt",
        type=str,
        required=True,
        help="Song description/prompt",
    )
    generate_parser.add_argument(
        "--lyrics",
        type=str,
        help="Song lyrics",
    )
    generate_parser.add_argument(
        "--style",
        type=str,
        help="Music style (e.g., 'pop', 'rock', 'electronic')",
    )
    generate_parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output directory",
    )
    generate_parser.add_argument(
        "--no-download",
        action="store_true",
        help="Generate without downloading",
    )

    # Batch command
    batch_parser = subparsers.add_parser(
        "batch",
        help="Generate multiple songs",
    )
    batch_parser.add_argument(
        "--prompts-file",
        type=str,
        help="File containing prompts (one per line)",
    )
    batch_parser.add_argument(
        "--prompts",
        nargs="+",
        help="List of prompts",
    )
    batch_parser.add_argument(
        "--delay",
        type=float,
        default=5.0,
        help="Delay between generations (seconds)",
    )
    batch_parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output directory",
    )

    # Navigate command
    nav_parser = subparsers.add_parser(
        "navigate",
        help="Navigate to a URL (for debugging)",
    )
    nav_parser.add_argument(
        "url",
        type=str,
        help="URL to navigate to",
    )
    nav_parser.add_argument(
        "--screenshot",
        type=str,
        help="Take screenshot and save to file",
    )

    # Download command
    download_parser = subparsers.add_parser(
        "download",
        help="Download song from URL",
    )
    download_parser.add_argument(
        "url",
        type=str,
        help="Suno song URL",
    )
    download_parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output directory",
    )

    return parser.parse_args()


async def cmd_init_config(args: argparse.Namespace) -> int:
    """Create default configuration file."""
    try:
        Config.create_default_config(args.config)
        print(f"Created default configuration file: {args.config}")
        print("\nEdit the configuration file with your credentials and settings.")
        return 0
    except Exception as e:
        print(f"Error creating config: {e}", file=sys.stderr)
        return 1


async def cmd_login(args: argparse.Namespace, config: Config) -> int:
    """Login to Suno account."""
    try:
        async with SunoAutomation(config) as suno:
            if args.google:
                success = await suno.login_with_google()
            else:
                success = await suno.login(args.email, args.password)

            if success:
                print("Login successful!")
                return 0
            else:
                print("Login failed. Check credentials and try again.", file=sys.stderr)
                return 1
    except Exception as e:
        print(f"Login error: {e}", file=sys.stderr)
        return 1


async def cmd_generate(args: argparse.Namespace, config: Config) -> int:
    """Generate a single song."""
    try:
        # Override config with command-line options
        if args.headless:
            config.set("browser.headless", True)
        if args.output:
            config.set("download.output_dir", args.output)

        async with SunoAutomation(config) as suno:
            # Login if credentials provided
            email = config.get("credentials.email")
            password = config.get("credentials.password")
            if email and password:
                await suno.login()

            # Generate song
            song_metadata = await suno.generate_song(
                prompt=args.prompt,
                lyrics=args.lyrics,
                style=args.style,
            )

            if song_metadata:
                print(f"Song generated: {song_metadata.title}")
                print(f"Song ID: {song_metadata.song_id}")

                if not args.no_download:
                    filepath = await suno.download_song(song_metadata)
                    if filepath:
                        print(f"Downloaded to: {filepath}")
                    else:
                        print("Download failed", file=sys.stderr)
                        return 1

                return 0
            else:
                print("Song generation failed", file=sys.stderr)
                return 1

    except Exception as e:
        print(f"Generation error: {e}", file=sys.stderr)
        return 1


async def cmd_batch(args: argparse.Namespace, config: Config) -> int:
    """Generate multiple songs in batch."""
    try:
        # Get prompts
        prompts = []
        if args.prompts:
            prompts = args.prompts
        elif args.prompts_file:
            prompts_file = Path(args.prompts_file)
            if prompts_file.exists():
                prompts = [
                    line.strip()
                    for line in prompts_file.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
            else:
                print(f"Prompts file not found: {args.prompts_file}", file=sys.stderr)
                return 1
        else:
            print("Either --prompts or --prompts-file is required", file=sys.stderr)
            return 1

        # Override config
        if args.headless:
            config.set("browser.headless", True)
        if args.output:
            config.set("download.output_dir", args.output)

        print(f"Starting batch generation of {len(prompts)} songs...")

        async with SunoAutomation(config) as suno:
            # Login if credentials provided
            email = config.get("credentials.email")
            password = config.get("credentials.password")
            if email and password:
                await suno.login()

            results = await suno.batch_generate(
                prompts=prompts,
                delay_between=args.delay,
                output_dir=args.output,
            )

            # Report results
            successful = sum(1 for r in results if r is not None)
            print(f"\nBatch generation complete: {successful}/{len(prompts)} successful")

            for i, result in enumerate(results):
                if result:
                    print(f"  [{i + 1}] {result}")
                else:
                    print(f"  [{i + 1}] Failed")

            return 0 if successful > 0 else 1

    except Exception as e:
        print(f"Batch generation error: {e}", file=sys.stderr)
        return 1


async def cmd_navigate(args: argparse.Namespace, config: Config) -> int:
    """Navigate to URL for debugging."""
    try:
        if args.headless:
            config.set("browser.headless", True)

        async with StealthBrowser(
            headless=config.get("browser.headless", False),
        ) as browser:
            await browser.page.goto(args.url)
            await browser.wait_for_load()

            print(f"Navigated to: {args.url}")
            print(f"Page title: {await browser.page.title()}")

            if args.screenshot:
                await browser.screenshot(args.screenshot)
                print(f"Screenshot saved to: {args.screenshot}")

            # Keep browser open for inspection
            print("\nPress Ctrl+C to close...")
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                pass

        return 0
    except Exception as e:
        print(f"Navigation error: {e}", file=sys.stderr)
        return 1


async def cmd_download(args: argparse.Namespace, config: Config) -> int:
    """Download song from URL."""
    try:
        from suno_stealth.utils import extract_song_id, SongMetadata

        song_id = extract_song_id(args.url)
        if not song_id:
            print("Could not extract song ID from URL", file=sys.stderr)
            return 1

        if args.headless:
            config.set("browser.headless", True)
        if args.output:
            config.set("download.output_dir", args.output)

        async with SunoAutomation(config) as suno:
            song_metadata = SongMetadata(
                song_id=song_id,
                page_url=args.url,
            )

            filepath = await suno.download_song(song_metadata)
            if filepath:
                print(f"Downloaded to: {filepath}")
                return 0
            else:
                print("Download failed", file=sys.stderr)
                return 1

    except Exception as e:
        print(f"Download error: {e}", file=sys.stderr)
        return 1


async def main() -> int:
    """Main entry point."""
    args = parse_arguments()

    # Handle init-config separately (no logging setup needed)
    if args.command == "init-config":
        return await cmd_init_config(args)

    # Load configuration
    config = Config(args.config)

    # Override debug setting
    if args.debug:
        config.set("logging.level", "DEBUG")

    # Setup logging
    setup_logging(config)

    # Route to appropriate command handler
    commands = {
        "login": cmd_login,
        "generate": cmd_generate,
        "batch": cmd_batch,
        "navigate": cmd_navigate,
        "download": cmd_download,
    }

    handler = commands.get(args.command)
    if handler:
        return await handler(args, config)
    else:
        print("No command specified. Use --help for usage information.", file=sys.stderr)
        return 1


def cli_main() -> int:
    """Synchronous wrapper for main()."""
    try:
        return asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(cli_main())
