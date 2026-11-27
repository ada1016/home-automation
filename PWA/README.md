# Home Gas Reading

A standalone, home-network PWA for submitting a Shin Shin Gas meter reading. The Python server owns the credentials and implements the same login, four-digit submission and confirmation checks as the Tab5 gas integration. It does not use Home Assistant, AppDaemon or Tab5 at runtime. The app does not submit in the background or queue readings offline.

## Run locally

Requires Python 3.9+ and network access from the server to Shin Shin Gas.

```sh
cd ~/Documents/home-automation/PWA
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python server.py
```

Before starting the server, create `secrets.yaml` in the `PWA` directory:

```yaml
gas_user_id: "your account number"
gas_phone_zone: "your phone area code"
gas_phone_number: "your phone number"
```

Quote the values to make leading zeros explicit. This file is ignored by Git. Alternatively, the environment variables `GAS_USER_ID`, `GAS_PHONE_ZONE`, and `GAS_PHONE_NUMBER` are used for any keys absent from the YAML file. YAML values take precedence. Restart the server after changing credentials.

Open `http://127.0.0.1:8080` on the server for a local check. Keep the credentials file private and do not commit it. The server binds to localhost by default. `HOST` and `PORT` can override the bind address and port.

For use on iPhone/iPad, put the server behind an HTTPS reverse proxy on the home network, with a certificate trusted by the device. Keep the Python server bound to localhost if the proxy is on the same machine. Open the HTTPS address in Safari, then choose Share → Add to Home Screen. iOS requires a secure context for the service worker; plain LAN HTTP can display the page but does not provide full PWA/offline behavior. Configure the proxy to forward requests to localhost:8080 and preserve paths. Restrict access to trusted home-network clients: the app has no individual user login, and anyone with access can submit readings. Do not expose it to the public internet. HTTPS also protects the reading and submission token in transit.

## Operation

The server logs in when the page loads and displays the company’s account details and history. Enter four digits, review the reading, then confirm. The result shows the company response and updated history. The screen displays success when the company response contains its success phrase. A history match alone is treated as unconfirmed. A history match may be an older record; the company is the final authority. If the result is unconfirmed or the connection drops, check the company record before retrying: the final request may already have been accepted. The app never automatically retries a submission. Only one submission can run at a time per server process.

## Verification

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Tests use mock responses and do not contact the gas company. The first real submission should be verified against the company record. This project does not deploy or configure a service.
