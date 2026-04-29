# Meta Business Suite Integration

This guide walks you through setting up Messenger, Instagram, and WhatsApp as booking channels. Customers on any of these platforms can chat with the booking agent, and the agent replies are sent back to the same thread.

Staff takeover works across all channels — when the agent escalates, staff replies are pushed back to the Meta thread automatically.

---

## Prerequisites

Before you begin, you need:

- A **Meta Developer account** ([developers.facebook.com](https://developers.facebook.com))
- A **Meta Business Manager** account with a verified business
- A **Facebook Page** (for Messenger + Instagram)
- An **Instagram Professional account** (Business or Creator) connected to that Facebook Page
- A **phone number** registered in Meta Business Manager (for WhatsApp Business)
- Your booking-agent server running with a public HTTPS URL (see [local-dev-tunnels.md](./local-dev-tunnels.md) for local development)

---

## 1. Create a Meta App

1. Go to [developers.facebook.com/apps](https://developers.facebook.com/apps)
2. Click **Create App**
3. Select app type **Business** — this is required for Messenger and WhatsApp products
4. Enter an app name (e.g. "Booking Agent") and your contact email
5. Select your Business Manager account
6. Click **Create App** and complete any CAPTCHA

You are now on the app dashboard. The remaining steps add products to this app.

---

## 2. Add Facebook Messenger

### 2.1 Add the Messenger product

1. On your app dashboard, scroll to **Add Products to Your App**
2. Find **Messenger** and click **Set Up**

### 2.2 Generate a Page Access Token

1. In the Messenger settings page, scroll to **Access Tokens**
2. Click **Add or Remove Pages** — authorize your Facebook Page
3. After the Page appears in the list, click **Generate Token** next to it
4. Copy the token — this is your **Page Access Token**
5. Store it as an environment variable (see section 7 below)

### 2.3 Subscribe to webhook fields

1. Scroll to **Webhooks** and click **Add Callback URL** (you will do this after setting up your tunnel — see [local-dev-tunnels.md](./local-dev-tunnels.md))
2. Once the callback URL is registered, subscribe to these fields:

| Field | Why |
|---|---|
| `messages` | Receive customer text messages |
| `messaging_postbacks` | Receive button/Get Started taps |

---

## 3. Add Instagram Messaging

### 3.1 Connect your Instagram account

1. Go to [business.facebook.com/settings](https://business.facebook.com/settings)
2. Under **Accounts > Pages**, select your Facebook Page
3. Click **Linked Accounts** (or **Settings > Linked Accounts**)
4. Connect your Instagram Professional account to this Page

### 3.2 Add the Instagram product

1. Go back to your app dashboard at [developers.facebook.com/apps](https://developers.facebook.com/apps)
2. Find **Instagram** under **Add Products to Your App** and click **Set Up**
3. Select **Instagram API with Instagram Login** (also called Instagram Graph API)

### 3.3 Configure Instagram messaging

1. In the Instagram settings for your app, scroll to **Instagram Login** and complete the setup
2. Under **Webhooks**, the same callback URL from section 2.3 is shared — you do not need to add a separate URL
3. Subscribe to the `messages` field for Instagram

Instagram messages use the same Page Access Token you generated in section 2.2.

---

## 4. Add WhatsApp Business

### 4.1 Add the WhatsApp product

1. On your app dashboard, find **WhatsApp** under **Add Products to Your App**
2. Click **Set Up**

### 4.2 Get your phone number ID and access token

1. In the WhatsApp settings page, you will see a **Phone Number ID** — copy it
2. Click **Generate Access Token** — copy the token
3. Both values are needed in your environment variables (section 7)

### 4.3 Subscribe to webhook fields

1. Under **Webhooks**, the same callback URL is shared (registered once in section 2.3)
2. Subscribe to these fields:

| Field | Why |
|---|---|
| `messages` | Receive customer messages |
| `message_status` | Receive delivery/read receipts (optional) |

---

## 5. Register Your Webhook

This step is done once — the same callback URL handles all three platforms.

1. In your app dashboard, go to **Webhooks** (under any product, they share the same config)
2. Click **Add Callback URL**
3. Enter your callback URL: `https://<your-domain>/webhook/meta`
   - For local development, use the tunnel URL from [local-dev-tunnels.md](./local-dev-tunnels.md)
4. Enter your **Verify Token** — this is a secret string you choose (e.g. `my-super-secret-verify-token`). The same value must be set in the `BOOKING_AGENT__META__VERIFY_TOKEN` environment variable
5. Click **Verify and Save** — Meta will send a `GET` request to your URL. If your server is running and the token matches, verification succeeds
6. After verification, subscribe to the webhook fields listed in sections 2.3, 3.3, and 4.4

If verification fails, check that:
- Your server is running and accessible at the URL
- The `BOOKING_AGENT__META__VERIFY_TOKEN` env var matches the token you entered
- The URL ends with `/webhook/meta`

---

## 6. WhatsApp Message Templates

WhatsApp requires approved **template messages** for proactive outreach (booking confirmations, reminders, etc.). You cannot send free-form messages to a customer unless they have messaged you in the last 24 hours.

### 6.1 How to create templates

1. Go to [business.facebook.com/settings](https://business.facebook.com/settings)
2. Select your **WhatsApp Business Account**
3. Click **Message Templates**
4. Click **Create Template**
5. Choose a category, enter the template name, select the language, and add the body text with variable placeholders
6. Click **Submit** — Meta reviews and approves (usually within minutes, sometimes up to 24 hours)

### 6.2 Template specs

Create these four templates in Meta Business Manager using the exact specs below.

---

#### `booking_confirmation`

| Field | Value |
|---|---|
| Category | UTILITY |
| Name | `booking_confirmation` |
| Language | `en_US` (or your preferred language code) |

**Body text:**

```
Hi {{1}}, your booking for {{2}} on {{3}} with {{4}} is confirmed. Reply to this message if you need to make changes.
```

| Variable | Placeholder | Example value |
|---|---|---|
| `{{1}}` | Customer name | `Jane Doe` |
| `{{2}}` | Service name | `Haircut` |
| `{{3}}` | Date and time | `May 15, 2026 at 2:00 PM` |
| `{{4}}` | Employee name | `Sarah` |

---

#### `booking_cancellation`

| Field | Value |
|---|---|
| Category | UTILITY |
| Name | `booking_cancellation` |
| Language | `en_US` |

**Body text:**

```
Hi {{1}}, your booking for {{2}} on {{3}} has been cancelled. Please reply to rebook at a different time.
```

| Variable | Placeholder | Example value |
|---|---|---|
| `{{1}}` | Customer name | `Jane Doe` |
| `{{2}}` | Service name | `Haircut` |
| `{{3}}` | Date and time | `May 15, 2026 at 2:00 PM` |

---

#### `appointment_updated`

| Field | Value |
|---|---|
| Category | UTILITY |
| Name | `appointment_updated` |
| Language | `en_US` |

**Body text:**

```
Hi {{1}}, your {{2}} appointment has been updated. New time: {{3}} with {{4}}. Previous time was {{5}}. Reply if you have any questions.
```

| Variable | Placeholder | Example value |
|---|---|---|
| `{{1}}` | Customer name | `Jane Doe` |
| `{{2}}` | Service name | `Haircut` |
| `{{3}}` | New date and time | `May 15, 2026 at 3:00 PM` |
| `{{4}}` | Employee name | `Sarah` |
| `{{5}}` | Old date and time | `May 15, 2026 at 2:00 PM` |

---

#### `appointment_reminder`

| Field | Value |
|---|---|
| Category | UTILITY |
| Name | `appointment_reminder` |
| Language | `en_US` |

**Body text:**

```
Hi {{1}}, this is a reminder for your {{2}} appointment on {{3}} with {{4}} — that's in {{5}} hours. See you then!
```

| Variable | Placeholder | Example value |
|---|---|---|
| `{{1}}` | Customer name | `Jane Doe` |
| `{{2}}` | Service name | `Haircut` |
| `{{3}}` | Date and time | `May 15, 2026 at 2:00 PM` |
| `{{4}}` | Employee name | `Sarah` |
| `{{5}}` | Hours until appointment | `24` |

---

#### `re_engagement`

| Field | Value |
|---|---|
| Category | MARKETING |
| Name | `re_engagement` |
| Language | `en_US` |

**Body text:**

```
Hi {{1}}, thanks for visiting {{2}}! We'd love to see you again. Reply to book your next appointment.
```

| Variable | Placeholder | Example value |
|---|---|---|
| `{{1}}` | Customer name | `Jane Doe` |
| `{{2}}` | Shop name | `Glow Spa` |

> **Note:** The `re_engagement` template uses the MARKETING category, which has stricter approval requirements. If Meta rejects it, you can switch to UTILITY and adjust the wording.

---

## 7. Environment Variables Reference

Add these to your `.env` file. All variables use the `BOOKING_AGENT__META__` prefix with `__` as the nested delimiter.

### Required (core)

| Variable | Description | Where to find |
|---|---|---|
| `BOOKING_AGENT__META__VERIFY_TOKEN` | Secret you chose for webhook verification | You choose this — any string |
| `BOOKING_AGENT__META__APP_SECRET` | App secret for signature verification | App dashboard → Settings → Basic → App Secret |
| `BOOKING_AGENT__META__PAGE_ACCESS_TOKENS__<PAGE_ID>` | Page access token for Messenger + Instagram | See section 2.2 — replace `<PAGE_ID>` with your Page's numeric ID |

### Required for WhatsApp

| Variable | Description | Where to find |
|---|---|---|
| `BOOKING_AGENT__META__PHONE_NUMBER_IDS__<PHONE_NUMBER_ID>` | Access token for WhatsApp messaging | See section 4.2 — replace `<PHONE_NUMBER_ID>` with the numeric phone number ID |

### Optional (tuning)

| Variable | Default | Description |
|---|---|---|
| `BOOKING_AGENT__META__GRAPH_API_VERSION` | `v21.0` | Meta Graph API version |
| `BOOKING_AGENT__META__TEMPLATE_BOOKING_CONFIRMATION` | `booking_confirmation` | Template name — must match the name in Business Manager |
| `BOOKING_AGENT__META__TEMPLATE_BOOKING_CANCELLATION` | `booking_cancellation` | Template name |
| `BOOKING_AGENT__META__TEMPLATE_APPOINTMENT_UPDATED` | `appointment_updated` | Template name — sent when appointment is edited |
| `BOOKING_AGENT__META__TEMPLATE_APPOINTMENT_REMINDER` | `appointment_reminder` | Template name |
| `BOOKING_AGENT__META__TEMPLATE_RE_ENGAGEMENT` | `re_engagement` | Template name |
| `BOOKING_AGENT__META__TEMPLATE_LANGUAGE_CODE` | `en_US` | Language code for all templates |
| `BOOKING_AGENT__META__REMINDER_HOURS_BEFORE` | `24` | Hours before appointment to send reminder |

### Example `.env` entries

```bash
# Meta Business Suite
BOOKING_AGENT__META__VERIFY_TOKEN=my-super-secret-verify-token
BOOKING_AGENT__META__APP_SECRET=abcdef1234567890abcdef1234567890
BOOKING_AGENT__META__PAGE_ACCESS_TOKENS__123456789012345=EAAxxxxxxxxxxxxxx
BOOKING_AGENT__META__PHONE_NUMBER_IDS__9876543210=EAAyyyyyyyyyyyyyy
BOOKING_AGENT__META__REMINDER_HOURS_BEFORE=24
```

To get your Page ID: go to your Facebook Page → **About** → **Page ID**, or use the Meta Business Manager.

---

## 8. Webhook Signature Verification

Every `POST /webhook/meta` request from Meta includes an `X-Hub-Signature-256` header. The app computes `HMAC-SHA256(APP_SECRET, raw_request_body)` and compares it to the header value.

- The `APP_SECRET` is found in your app dashboard: **Settings → Basic → App Secret**
- This ensures that incoming requests are genuinely from Meta, not from a third party
- You do not need to do anything special — the app handles this automatically as long as `BOOKING_AGENT__META__APP_SECRET` is set correctly

---

## 9. Troubleshooting

### Webhook verification fails (GET returns 403)

- **Wrong verify token**: ensure the value in `BOOKING_AGENT__META__VERIFY_TOKEN` exactly matches what you entered in the Meta Portal
- **Server not reachable**: confirm your tunnel is running and the URL is correct — open `https://<your-url>/webhook/meta?hub.mode=subscribe&hub.verify_token=<your-token>&hub.challenge=test` in a browser; you should see `test` in the response
- **Wrong URL path**: the path must be exactly `/webhook/meta`

### Messages not received after sending from Messenger/WhatsApp

- **Webhook fields not subscribed**: go to the app dashboard → Webhooks → ensure `messages` is checked for each platform
- **App not in Live mode**: while testing, your app can be in Development mode, but only app admins/testers can interact with it. Go to **App Review → Make Public** if you need real users
- **Page not subscribed**: in Messenger settings, ensure the Page is listed under **Access Tokens** with an active token

### Template messages fail or are rejected

- **Template not approved**: check the status in Business Manager → Message Templates. Only approved templates can be sent
- **Wrong variable count**: ensure the number of variables sent matches the template exactly — for example, `booking_confirmation` expects exactly 4 variables
- **24-hour window**: free-form (non-template) messages can only be sent within 24 hours of the customer's last message. Template messages bypass this restriction
- **Wrong template name**: the environment variable values must exactly match the template names in Business Manager (case-sensitive)

### Images or voice notes not processed

- **Azure OpenAI not configured**: media transcription requires the same `BOOKING_AGENT__AZURE_OPENAI__*` settings used for the agent. Ensure these are set and the model supports vision/audio
- **Media download fails**: WhatsApp media URLs expire quickly. The app downloads media immediately upon receiving the webhook event

### Staff replies not reaching the customer on Meta

- **Conversation platform is WEB**: the outbound bridge only fires for non-WEB conversations
- **Token expired**: Page Access Tokens can expire. If you used a temporary token, generate a new one. For production, use a long-lived or system-user token
- **Customer blocked the Page**: the API call will return an error — check your server logs
