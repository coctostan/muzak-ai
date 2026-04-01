# Muzak AI

Play your album list from a Google Sheet on all your speakers — Sonos group + Cambridge Audio CXN v2 — powered by Tidal and Home Assistant.

---

## What you need before starting

- A Mac (this runs on your Mac in the background)
- Python 3.12+ (`python3 --version` to check — if not, install from [python.org](https://www.python.org/downloads/))
- [Homebrew](https://brew.sh) installed (open Terminal and run `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` if you don't have it)
- A Tidal account
- Your Sonos speakers and CXN v2 on the same WiFi network as your Mac
- The Google Sheet with your album list (Rank / Artist / Album / Year columns)

---

## Setup (one-time, ~15 minutes)

### Step 1: Get the project on your Mac

Open **Terminal** (search for it in Spotlight) and run:

```bash
cd ~/claude/muzak-ai
./setup.sh
```

This installs everything. Wait for it to finish.

---

### Step 2: Start Home Assistant

```bash
./start.sh
```

Leave this Terminal window open (it's running the server). Open a **new Terminal window** for the remaining steps.

Now open your browser to: **http://localhost:8123**

- Create an account (remember this — it's your HA login)
- HA will automatically find your Sonos speakers
- Add your CXN v2:
  1. Click **Settings** (gear icon, bottom-left)
  2. Click **Devices & services**
  3. Click **+ Add Integration** (bottom-right)
  4. Search for **Cambridge Audio**
  5. Enter your CXN v2's IP address (find this in the StreamMagic app or your router)

---

### Step 3: Get your device entity IDs

Still in Home Assistant at http://localhost:8123:

1. Click **Settings** → **Devices & services**
2. Click on your **Sonos** integration → click on the speaker you want as the "main" one
3. Look for the **Entity ID** — it looks like `media_player.living_room`
4. Write it down
5. Do the same for your **Cambridge Audio** device — something like `media_player.cxn_v2`

---

### Step 4: Create a Home Assistant access token

1. In HA, click your **profile icon** (bottom-left of the sidebar)
2. Scroll down to **Security** tab
3. Under **Long-Lived Access Tokens**, click **Create Token**
4. Name it `muzak` and click OK
5. **Copy the token** (you only see it once!)

---

### Step 5: Set up Google Sheets access

This lets the script read your album spreadsheet. One-time setup:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (call it "Muzak" or whatever)
3. Enable the Google Sheets API:
   - Go to [Sheets API page](https://console.cloud.google.com/apis/library/sheets.googleapis.com)
   - Click **Enable**
4. Create OAuth credentials:
   - Go to [Credentials page](https://console.cloud.google.com/apis/credentials)
   - Click **+ Create Credentials** → **OAuth client ID**
   - If asked to configure a consent screen:
     - Choose **External**, click Create
     - Fill in app name ("Muzak"), your email, and save through the remaining screens
   - Back on Credentials: **+ Create Credentials** → **OAuth client ID**
   - Application type: **Desktop app**
   - Name: `Muzak`
   - Click **Create**
   - Click **Download JSON**
5. Move the downloaded file into the muzak-ai folder and rename it:

```bash
mv ~/Downloads/client_secret_*.json ~/claude/muzak-ai/client_secret.json
```

---

### Step 6: Fill in your config

Open the config file in a text editor:

```bash
open -e ~/claude/muzak-ai/config.yaml
```

Fill in:
- `home_assistant.token` — the token from Step 4
- `home_assistant.sonos_entity` — entity ID from Step 3 (e.g., `media_player.living_room`)
- `home_assistant.cambridge_entity` — entity ID from Step 3 (e.g., `media_player.cxn_v2`)
- The sheet ID is already set. If you're using a different sheet, grab the ID from the URL

Save and close.

---

### Step 7: First run

```bash
./sync_and_play.sh --list
```

This will:
- Open your browser to log into Google (one time) — click Allow
- Open your browser to log into Tidal (one time) — follow the prompts
- Show you the album list from the sheet (dry run, no music yet)

If the list looks right:

```bash
./sync_and_play.sh
```

Music should start on all speakers!

---

## Day-to-day use

| What you want | Command |
|---|---|
| Play everything | `./sync_and_play.sh` |
| Stop all music | `./sync_and_play.sh --stop` |
| See what would play | `./sync_and_play.sh --list` |
| Shuffle the albums | `./sync_and_play.sh --shuffle` |
| Sonos only | `./sync_and_play.sh --sonos-only` |
| CXN v2 only | `./sync_and_play.sh --cambridge-only` |

Home Assistant also runs a dashboard at **http://localhost:8123** where you can control playback with a UI.

---

## Auto-start Home Assistant on login

So you don't have to run `./start.sh` every time you restart your Mac:

```bash
./install_autostart.sh
```

To undo: `launchctl unload ~/Library/LaunchAgents/com.muzakai.homeassistant.plist`

---

## Troubleshooting

**"Can't reach HA" error when running sync_and_play.sh**
→ Make sure Home Assistant is running: `./start.sh` (or check if autostart is set up)

**Sonos speakers not showing in HA**
→ Make sure your Mac is on the same WiFi as your speakers. Restart HA if needed.

**Google login expired**
→ Delete `.google_token.json` and run again — it will re-open the browser login.

**Tidal login expired**
→ Delete `.tidal_session.json` and run again.

**"Entity not found" error**
→ Double-check the entity IDs in `config.yaml` match what's in HA (Settings → Devices).

**CXN v2 not found in HA**
→ Make sure you added the Cambridge Audio integration manually (Step 2). You need the CXN v2's IP address.
