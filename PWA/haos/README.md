# Home Gas Reading for HAOS

This local Home Assistant app runs the standalone PWA in its own container. It does not use AppDaemon, Tab5, or Home Assistant entities. It exposes port 8080 on the HAOS host; it is intended for trusted home-network use. There is no login on this port, so anyone who can access it can view account details and submit a reading. Do not publish the port or connect it to a public tunnel. Plain HTTP does not encrypt network traffic and does not provide full PWA/service-worker functionality on phones.

## Install when ready

1. Copy the entire `gas_reading` folder into the HAOS local apps directory (`/addons/gas_reading`; some file managers label it `addons` or `local_apps`). The folder must contain `config.yaml` and `Dockerfile` at its top level. Do **not** copy the Mac's `secrets.yaml` into this folder.
2. In Home Assistant, go to Settings → Apps → app store, select the menu and check for updates/reload local apps. Find **Home Gas Reading** under local apps and install it. The Supervisor builds the image locally; internet access is needed to retrieve the base image and Python packages.
3. Open the app's Configuration tab and enter the three gas account values. Enter the phone area code as text, preserving any leading zero. Save. They are stored as app options on HAOS, not included in the package or delivered to the browser.
4. Start the app and check its log. On a device connected to your home network, open `http://192.168.68.25:8080`. The HAOS address must actually be `192.168.68.25`, and the host port must be available. Reserve that IP in your router to keep the shortcut stable.
5. In Safari, use Share → Add to Home Screen. Local HTTPS would be needed for full PWA functionality, including the service worker.

Stopping or restarting this app is independent of AppDaemon and Tab5. An unconfirmed result may mean the company received the request; check its record before retrying. No real submission is needed to test page loading.

## Updating the package

After changing PWA source, run `python3 haos/build_package.py` from `PWA`, copy the refreshed folder to HAOS, and use the HA app store's reload/check for updates and the app's Rebuild action. The generated app directory contains a snapshot of the PWA; version `config.yaml` changes when distributing updates. Rebuild/restart is an explicit later deployment step.
