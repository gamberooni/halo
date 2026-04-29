# Local Dev Tunnels

Meta requires a **publicly accessible HTTPS URL** for webhook delivery. When developing locally, `localhost:8000` is not reachable from Meta's servers. A tunnel exposes your local server to the internet with a real HTTPS URL.

This guide covers two options: **Cloudflare Tunnel** (recommended) and **ngrok**.

---

## Option A: Cloudflare Tunnel (Recommended)

Cloudflare Tunnel (`cloudflared`) is free, requires no account for quick-tunnel mode, and gives you a stable HTTPS URL.

### 1. Install

**macOS (Homebrew):**
```bash
brew install cloudflare/cloudflare/cloudflared
```

**Linux:**
```bash
# Debian/Ubuntu
curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb -o cloudflared.deb
sudo dpkg -i cloudflared.deb

# Arch
pacman -S cloudflared
```

**Windows:**
```bash
winget install Cloudflare.cloudflared
```

### 2. Start the tunnel

First, make sure your booking-agent server is running:

```bash
uv run booking-agent serve
```

Then, in a separate terminal, start the tunnel:

```bash
cloudflared tunnel --url http://localhost:8000
```

You will see output like:

```
+--------------------------------------------------------------------------------------------+
|  Your quick Tunnel has been created! Visit it at (it may take some time to be reachable):  |
|  https://random-words-abc123.trycloudflare.com                                             |
+--------------------------------------------------------------------------------------------+
```

Copy the `https://random-words-abc123.trycloudflare.com` URL — this is your public URL.

### 3. Register the URL in Meta Developer Portal

1. Go to [developers.facebook.com/apps](https://developers.facebook.com/apps) and select your app
2. On the left sidebar, go to **Webhooks** (under any product)
3. If not already set up, click **Add Callback URL**
4. Enter:
   - **Callback URL**: `https://<your-tunnel-url>/webhook/meta`
   - **Verify Token**: the value of your `BOOKING_AGENT__META__VERIFY_TOKEN` env var
5. Click **Verify and Save**

Meta will send a `GET` request to verify. If it succeeds, the webhook is active.

### 4. Restarting

The quick-tunnel URL **changes each time you start a new tunnel**. If you restart `cloudflared`, you need to:

1. Copy the new URL from the terminal output
2. Update the callback URL in the Meta Developer Portal (Webhooks → Edit → new URL → Verify and Save)

To avoid this, you can create a **named persistent tunnel** (requires a free Cloudflare account and a domain on Cloudflare):

```bash
cloudflared tunnel login                  # authenticate once
cloudflared tunnel create booking-agent   # creates a named tunnel
cloudflared tunnel route dns booking-agent booking-agent.yourdomain.com
cloudflared tunnel run booking-agent      # starts the tunnel — same URL every time
```

This is optional for development but recommended if you restart frequently.

---

## Option B: ngrok

ngrok is a popular alternative. The free tier requires an account and generates a random URL that changes on every restart.

### 1. Install and authenticate

**macOS:**
```bash
brew install ngrok/ngrok/ngrok
```

**Linux:**
```bash
curl -s https://ngrok-agent.s3.amazonaws.com/ngrok.asc | sudo tee /etc/apt/trusted.gpg.d/ngrok.asc > /dev/null
echo "deb https://ngrok-agent.s3.amazonaws.com buster main" | sudo tee /etc/apt/sources.list.d/ngrok.list
sudo apt update && sudo apt install ngrok
```

Sign up at [ngrok.com](https://ngrok.com) (free), then authenticate:

```bash
ngrok config add-authtoken <your-auth-token>
```

### 2. Start the tunnel

```bash
ngrok http 8000
```

You will see a dashboard in the terminal with a forwarding URL like:

```
Forwarding  https://abc1-2-3-4-5.ngrok-free.app -> http://localhost:8000
```

Copy the `https://` URL.

### 3. Register the URL in Meta Developer Portal

Same steps as Cloudflare Tunnel (see above) — enter `https://<ngrok-url>/webhook/meta` as the callback URL.

### 4. Restarting

**The URL changes on every restart on the free tier.** You must update the Meta Portal callback URL each time. A paid plan gives you a fixed subdomain.

---

## Recommended Local Dev Workflow

Follow this order every time you start a development session:

1. **Start PostgreSQL**
   ```bash
   docker compose up -d
   ```

2. **Start the booking-agent server**
   ```bash
   uv run booking-agent serve
   ```

3. **Start the tunnel** (in a separate terminal)
   ```bash
   # Cloudflare
   cloudflared tunnel --url http://localhost:8000

   # or ngrok
   ngrok http 8000
   ```

4. **Copy the tunnel URL** from the terminal output

5. **Update the Meta webhook URL** (only if the URL changed since last session)
   - Go to Meta Developer Portal → your app → Webhooks → Edit
   - Paste the new URL + verify token → Verify and Save

6. **Test** — send a message to your Facebook Page, Instagram DM, or WhatsApp number. You should see the request arrive in your server logs:
   ```
   INFO: GET /webhook/meta?hub.mode=subscribe&... 200 OK
   INFO: POST /webhook/meta 200 OK
   ```

## Tips

- **Keep the tunnel terminal open** — closing it kills the tunnel and Meta cannot reach your server
- **Check server logs** — if Meta is not reaching your server, check that the tunnel URL is correct and the server is running on port 8000
- **Two terminals minimum** — one for the server, one for the tunnel. A third is useful for running tests or checking logs
- **Rate limiting during testing** — Meta may throttle if you send too many messages in quick succession from the same test account. Use different test accounts if needed
