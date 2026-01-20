# Suno Stealth Automation

Stealth Playwright automation for Suno.com with anti-detection capabilities.

## Features

- **Stealth Browser**: Multiple anti-detection techniques to bypass Cloudflare and bot detection
- **Login Automation**: Support for email/password and Google OAuth login
- **Song Generation**: Automated song creation with prompts, lyrics, and style options
- **Download**: Automatic download of generated songs with metadata
- **Batch Processing**: Generate multiple songs in sequence
- **Session Persistence**: Cookie/session storage for re-authentication
- **CLI Interface**: Command-line tool for easy operation
- **Configurable**: YAML/JSON configuration file support

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Install Playwright Browsers

```bash
playwright install chromium
```

## Configuration

### Create Default Configuration

```bash
python suno_cli.py init-config
```

This creates a `config.yaml` file with default settings.

### Edit Configuration

Edit `config.yaml` with your credentials:

```yaml
credentials:
  email: "your-email@example.com"
  password: "your-password"

browser:
  headless: false  # Set to true for production
```

## Usage

### Login to Account

```bash
# Using credentials from config
python suno_cli.py login

# Using command-line arguments
python suno_cli.py login --email user@example.com --password secret123

# Using Google OAuth (requires manual 2FA interaction)
python suno_cli.py login --google
```

### Generate a Single Song

```bash
# Basic generation
python suno_cli.py generate --prompt "A catchy pop song about summer"

# With lyrics
python suno_cli.py generate --prompt "Rock song" --lyrics "Verse 1: Summer days are here..."

# With style
python suno_cli.py generate --prompt "Electronic track" --style "synthwave"

# Generate without downloading
python suno_cli.py generate --prompt "Test song" --no-download

# Headless mode
python suno_cli.py generate --headless --prompt "Background music"
```

### Batch Generate

```bash
# From command-line prompts
python suno_cli.py batch --prompts "Song 1" "Song 2" "Song 3"

# From file (one prompt per line)
python suno_cli.py batch --prompts-file prompts.txt

# With custom delay between generations
python suno_cli.py batch --prompts-file prompts.txt --delay 10
```

### Download Song from URL

```bash
python suno_cli.py download https://suno.com/song/abc123
```

### Debug Navigation

```bash
# Navigate to URL and take screenshot
python suno_cli.py navigate https://suno.com --screenshot debug.png
```

## Programmatic Usage

```python
import asyncio
from suno_stealth import Config, SunoAutomation

async def main():
    config = Config("config.yaml")

    async with SunoAutomation(config) as suno:
        # Login
        await suno.login()

        # Generate song
        song = await suno.generate_song(
            prompt="A chill lo-fi beat",
            style="lo-fi hip hop"
        )

        # Download
        if song:
            await suno.download_song(song)

asyncio.run(main())
```

## Project Structure

```
suno_stealth/
├── __init__.py           # Package initialization
├── browser.py            # Stealth browser implementation
├── config.py             # Configuration management
├── suno_automation.py    # Core Suno automation logic
└── utils.py              # Utility functions

suno_cli.py              # CLI entry point
config.yaml              # Configuration file
requirements.txt          # Python dependencies
```

## Stealth Techniques

The automation implements multiple anti-detection measures:

1. **User Agent Rotation**: Randomized realistic user agents
2. **Fingerprinting Evasion**: Hides automation indicators
3. **Human-like Interactions**: Randomized typing delays and mouse movements
4. **Browser Launch Args**: Anti-detection flags
5. **JavaScript Injection**: Overrides navigator properties
6. **Rate Limiting**: Built-in request throttling

## Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `browser.headless` | bool | false | Run browser in headless mode |
| `browser.user_data_dir` | str | "./suno_data" | Persistent data directory |
| `browser.cookie_file` | str | "./suno_cookies.json" | Cookie storage path |
| `browser.proxy` | dict | null | Proxy configuration |
| `generation.wait_timeout` | int | 300 | Max wait for generation (s) |
| `download.output_dir` | str | "./suno_output" | Download directory |
| `logging.level` | str | "INFO" | Logging verbosity |

## Notes and Limitations

### Anti-Bot Measures

Suno.com may implement various anti-bot measures:

1. **Cloudflare Protection**: The stealth browser includes multiple evasion techniques, but Cloudflare may still challenge the browser occasionally
2. **Rate Limiting**: Built-in rate limiter helps avoid triggering limits
3. **CAPTCHA**: If CAPTCHA appears, manual intervention is required
4. **2FA**: Google OAuth requires manual 2FA completion

### Selector Updates

The CSS selectors in `suno_automation.py` may need updates if Suno changes their UI. Key selectors:

```python
SELECTORS = {
    "login_button": "button:has-text('Log in')",
    "prompt_input": "textarea[placeholder*='describe']",
    "generate_button": "button:has-text('Generate')",
    # ... more selectors
}
```

### Session Persistence

Cookies are saved to `suno_cookies.json` for session persistence. The automation will attempt to reuse existing sessions before re-authenticating.

### Headless Mode

For production use, enable headless mode in config or with `--headless` flag. Note that some anti-bot systems are more aggressive in headless mode.

## Troubleshooting

### Login Fails

1. Verify credentials in `config.yaml`
2. Try logging in manually first to ensure account is active
3. Check for CAPTCHA or 2FA requirements
4. Enable debug logging: `--debug`

### Generation Timeout

1. Increase `generation.wait_timeout` in config
2. Check if Suno is experiencing issues
3. Verify you have available credits on your account

### Download Fails

1. Check if download button exists (UI may have changed)
2. Verify output directory permissions
3. Try manual download from browser to confirm song is available

### Cloudflare Challenge

If Cloudflare challenges persist:

1. Increase delays between operations
2. Use a residential proxy
3. Consider manual browser session for initial login

## License

This is a security research simulation tool. Use responsibly and in accordance with Suno's terms of service.
