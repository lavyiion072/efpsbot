# EFPS Gujarat Portal Automation Bot

A robust, maintainable Selenium-Python automation framework for the EFPS (e-Filing Processing System) Gujarat portal. This bot safely handles login, biometric authentication, and post-login navigation while respecting security requirements and providing clear operator guidance.

## ⚠️ Security & Compliance Notice

**IMPORTANT:** This automation must only be used with accounts you control or have explicit permission for. The bot is designed to **NEVER** bypass CAPTCHA, biometric authentication, or any MFA requirements. It will always prompt the operator for manual completion of these security steps.

## Features

- ✅ **Safe Authentication**: Never bypasses CAPTCHA or biometric requirements
- ✅ **Session Persistence**: Saves and restores browser sessions/cookies
- ✅ **Operator Guidance**: Clear prompts for manual steps with desktop notifications
- ✅ **Robust Error Handling**: Retry logic with exponential backoff
- ✅ **Comprehensive Logging**: Timestamped logs with configurable levels
- ✅ **Screenshot Capture**: Automatic artifacts for debugging and audit
- ✅ **Cross-Platform**: Supports Chrome and Edge browsers
- ✅ **Scheduling**: Cron-like scheduling for automated runs
- ✅ **Headless Support**: Optional headless mode (with warnings)
- ✅ **Smoke Testing**: Built-in validation tests

## Requirements

- Python 3.10+
- Chrome or Edge browser
- Internet connection
- Biometric device (for authentication)
- Windows/Linux/macOS

## Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd efpsbot

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
```

### 2. Configure Credentials

Edit `.env` file with your credentials:

```bash
# Required credentials
EFPS_USER=your_sso_login_id
EFPS_PASS=your_password

# Optional settings
HEADLESS=false
DEBUG_MODE=false
```

### 3. Run Smoke Tests

```bash
# Test basic functionality (no authentication required)
python main.py --test
```

### 4. Run Automation

```bash
# Interactive mode (recommended)
python main.py

# With persistent browser profile
python main.py --profile-dir ./browser-profile

# Debug mode with verbose logging
python main.py --debug
```

## Usage Examples

### Manual Execution

```bash
# Basic run
python main.py

# Force new login (ignore saved cookies)
python main.py --force-login

# Use specific browser profile
python main.py --profile-dir ./my-profile
```

### Scheduled Execution

```bash
# Daily at 9 AM
python main.py --schedule "0 9 * * *"

# Weekdays at 9 AM (Monday-Friday)
python main.py --schedule "0 9 * * 1-5"

# Every 4 hours
python main.py --schedule "0 */4 * * *"
```

### Testing

```bash
# Run smoke tests
python main.py --test

# Run tests in headless mode
python main.py --test --headless
```

## Automation Flow

1. **Browser Initialization**: Launches Chrome/Edge with optimal settings
2. **Session Check**: Attempts to restore saved session/cookies
3. **Login Form**: Fills username and password fields
4. **CAPTCHA Handling**: Prompts operator to solve CAPTCHA manually
5. **Login Submission**: Submits login form
6. **FPSUID Entry**: Enters FPSUID number when prompted (2738)
7. **Authentication Selection**: Selects Biometric authentication type (if dropdown present)
8. **Device Selection**: Automatically selects "Ready" biometric devices
9. **Biometric Capture**: Guides operator through biometric scanning
10. **Post-Login Navigation**: Navigates to RD Service → Home → File menu
11. **Session Saving**: Saves cookies for future runs

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `EFPS_USER` | SSO Login ID | - | ✅ |
| `EFPS_PASS` | Password | - | ✅ |
| `FPSUID` | FPSUID number (appears after login) | `2738` | ❌ |
| `BROWSER_TYPE` | Browser (`chrome`, `edge`, `auto`) | `auto` | ❌ |
| `HEADLESS` | Headless mode | `false` | ❌ |
| `PROFILE_DIR` | Browser profile directory | - | ❌ |
| `ELEMENT_TIMEOUT` | Element wait timeout (seconds) | `20` | ❌ |
| `DEBUG_MODE` | Enable debug logging | `false` | ❌ |
| `ENABLE_NOTIFICATIONS` | Desktop notifications | `true` | ❌ |

### Selectors Configuration

The bot uses placeholder selectors that need to be updated with real page selectors. Update these in `efps_bot/config.py`:

```python
# Updated selectors based on actual EFPS portal HTML
SSO_LOGIN_SELECTOR = 'input[name="userMailId"]'
PASSWORD_SELECTOR = 'input[name="userPassword"]'
CAPTCHA_SELECTOR = 'input[name="clientCaptcha"]'
AUTH_DROPDOWN = 'select[name="AuthType"]'
LOGIN_BTN = 'button[id="btnlogin"]'
FPSUID_SELECTOR = 'input[name="fpsUserId"]'
AUTHENTICATION_BTN = 'button[id="btnLogin"]'
# ... etc
```

To find selectors:
1. Open browser developer tools (F12)
2. Navigate to login page
3. Right-click elements → "Inspect"
4. Copy CSS selector or XPath

## Project Structure

```
efpsbot/
├── main.py                 # Entry point with CLI arguments
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── README.md              # This documentation
├── efps_bot/              # Main package
│   ├── __init__.py        # Package initialization
│   ├── automation.py      # Main orchestration
│   ├── browser_manager.py # Browser and session handling
│   ├── config.py          # Configuration management
│   ├── login.py           # Login flow automation
│   ├── device_handler.py  # Biometric device management
│   ├── post_login.py      # Post-authentication navigation
│   ├── scheduler.py       # Task scheduling
│   ├── tests.py           # Smoke tests
│   └── utils.py           # Helper functions
├── logs/                  # Log files (auto-created)
├── artifacts/             # Screenshots and debug data (auto-created)
├── cookies/               # Session cookies (auto-created)
└── screenshots/           # Screenshots (auto-created)
```

## Operator Experience

### Manual Steps Required

1. **CAPTCHA Solving**: When CAPTCHA appears, solve it in the browser
2. **Biometric Device Selection**: If no "Ready" device found, select manually
3. **Biometric Scanning**: Complete fingerprint/face scan when prompted

### Notifications

- Desktop notifications for manual steps (if enabled)
- Console prompts with clear instructions
- Progress updates and error notifications

### Prompts Example

```
[INFO] Please solve the CAPTCHA in the browser and press Enter when done...
[INFO] Biometric capture process started. Please complete the scan when prompted on the device.
[INFO] Please select a biometric device from the browser header and press Enter when done...
```

## Scheduling Examples

### Cron Expressions

```bash
# Daily at 9 AM
"0 9 * * *"

# Weekdays at 9 AM
"0 9 * * 1-5"

# Every hour during business hours
"0 9-17 * * 1-5"

# Every 30 minutes
"*/30 * * * *"
```

### APScheduler Examples

```python
from efps_bot.scheduler import EFPSScheduler

scheduler = EFPSScheduler()

# Daily at 9 AM
scheduler.add_daily_job(hour=9, minute=0)

# Weekdays at 9 AM
scheduler.add_weekday_job(hour=9, minute=0)

# Every 4 hours
scheduler.add_interval_job(hours=4)

scheduler.start()
```

## Docker Deployment

### Dockerfile Example

```dockerfile
FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Install Chrome
RUN wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.list \
    && apt-get update \
    && apt-get install -y google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash efps
USER efps

# Run the application
CMD ["python", "main.py"]
```

### Docker Limitations

⚠️ **Important**: Docker containers cannot access:
- Local biometric hardware
- GUI for manual interactions
- Host system's browser profiles

For production use with biometric authentication, run directly on host system.

### Docker Run Command

```bash
# Build image
docker build -t efps-bot .

# Run with environment file
docker run --rm -it \
  --env-file .env \
  -v $(pwd)/artifacts:/app/artifacts \
  -v $(pwd)/logs:/app/logs \
  efps-bot
```

## Troubleshooting

### Common Issues

1. **"Element not found" errors**
   - Update selectors in `config.py` with current page selectors
   - Check if page structure changed

2. **Browser launch failures**
   - Ensure Chrome/Edge is installed and up-to-date
   - Check WebDriver compatibility
   - Try running with `--profile-dir ./browser-profile` for persistent profile
   - Check Windows PATH for browser executables

3. **Session not restoring**
   - Clear cookies directory and try fresh login
   - Check if portal session expired

4. **Biometric device not found**
   - Ensure device drivers are installed
   - Try with persistent browser profile
   - Check device manager for biometric hardware

5. **"[WinError 193] %1 is not a valid Win32 application"**
   - This indicates ChromeDriver architecture mismatch
   - Ensure you have the correct ChromeDriver for your Windows architecture (32-bit vs 64-bit)
   - Try Edge browser as fallback: set `BROWSER_TYPE=edge` in .env
   - Check Chrome installation and reinstall if necessary

### Debug Mode

Enable debug logging for detailed troubleshooting:

```bash
python main.py --debug
```

### Logs and Artifacts

- **Logs**: `logs/efps_bot.log`
- **Screenshots**: `artifacts/run_YYYYMMDD_HHMMSS/screenshots/`
- **Page Sources**: `artifacts/run_YYYYMMDD_HHMMSS/html/`
- **Cookies**: `cookies/efps_cookies.json`

## Development

### Running Tests

```bash
# All tests
python -m pytest efps_bot/tests.py -v

# Smoke tests only
python main.py --test
```

### Code Style

```bash
# Format code
black efps_bot/ main.py

# Lint code
flake8 efps_bot/ main.py

# Type checking
mypy efps_bot/ main.py
```

### Adding New Features

1. Create feature branch
2. Add tests for new functionality
3. Update documentation
4. Submit pull request

## Security Best Practices

- ✅ Never store credentials in code
- ✅ Use environment variables for secrets
- ✅ Enable 2FA/MFA on accounts
- ✅ Regularly rotate credentials
- ✅ Monitor access logs
- ✅ Use HTTPS for all communications

## License

This project is provided as-is for educational and legitimate automation purposes. Users are responsible for complying with applicable laws and terms of service.

## Support

For issues and questions:
1. Check logs in `logs/efps_bot.log`
2. Review screenshots in `artifacts/`
3. Run smoke tests: `python main.py --test`
4. Check selector validity in browser dev tools

## Changelog

### v1.0.0
- Initial release
- Complete EFPS automation framework
- Session persistence and cookie management
- Biometric device handling
- Comprehensive error handling and logging
- Scheduling support
- Smoke testing framework