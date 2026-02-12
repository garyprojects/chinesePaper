# Firewall Setup Guide - Chinese Papers Q&A Generator

## Check Port Availability

Before starting the server, check if your chosen port is available:

**Windows:**
```powershell
# Check if port 8001 is available
netstat -an | findstr :8001
# If no output, port is available. If you see LISTENING, port is in use.

# Check multiple ports at once
netstat -an | findstr ":8000 :8001 :8002"
```

**macOS/Linux:**
```bash
# Check if port 8001 is available
lsof -i :8001
# If no output, port is available. If you see a process, port is in use.

# Check multiple ports
lsof -i :8000 -i :8001 -i :8002
```

## Quick Start Commands

**Default Port (8000):**
```powershell
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Custom Port (8001 or any available port):**
```powershell
.\.venv\Scripts\python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

## Windows Firewall Rules

### Add Firewall Rule

**PowerShell (run as Administrator):**

For port 8000 (default):
```powershell
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

For custom port (e.g., 8001):
```powershell
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8001 -Protocol TCP -Action Allow
```

For multiple ports:
```powershell
New-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator" -Direction Inbound -LocalPort 8000,8001,8002 -Protocol TCP -Action Allow
```

**GUI Method:**
1. Open Windows Defender Firewall → Advanced Settings
2. Inbound Rules → New Rule
3. Port → TCP → Specific local ports: `8000` (or your custom port)
4. Allow the connection → Apply to all profiles
5. Name: "Chinese Papers Q&A Generator"

### List Existing Firewall Rules

```powershell
# List all rules for this application
Get-NetFirewallRule -DisplayName "*Chinese Papers*"

# List rules for specific port
Get-NetFirewallRule | Where-Object {$_.DisplayName -like "*Chinese Papers*"} | Get-NetFirewallPortFilter
```

### Remove Firewall Rule

```powershell
# Remove by display name
Remove-NetFirewallRule -DisplayName "Chinese Papers Q&A Generator"

# Remove by port (if multiple rules exist)
Get-NetFirewallRule | Where-Object {$_.DisplayName -like "*Chinese Papers*"} | Remove-NetFirewallRule
```

## macOS Firewall

```bash
# Allow Python through firewall
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /path/to/python
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblockapp /path/to/python

# Check firewall status
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
```

## Linux Firewall (ufw)

```bash
# Allow specific port
sudo ufw allow 8000/tcp
sudo ufw allow 8001/tcp

# Allow port range
sudo ufw allow 8000:8010/tcp

# Check firewall status
sudo ufw status

# Remove rule
sudo ufw delete allow 8000/tcp
```

## Common Ports

- **8000** - Default port
- **8001** - Recommended alternative when 8000 is in use
- **8002** - Alternative
- **8080** - Common web development port
- **8888** - Alternative

## Troubleshooting

**Port still blocked after adding firewall rule:**
1. Verify rule was created: `Get-NetFirewallRule -DisplayName "*Chinese Papers*"`
2. Check if rule is enabled: Rule should show `Enabled: True`
3. Restart the application after adding firewall rule
4. Check Windows Firewall is not disabled

**Multiple services on different ports:**
- Each port needs its own firewall rule
- Or create one rule with multiple ports: `-LocalPort 8000,8001,8002`