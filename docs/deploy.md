# Single-origin deployment

Build the front end with ./ops/bundle.sh. It uses a Next.js static export with a same-origin API at /api. The web server mounts only the export. The application fails startup if the two keys are short or identical.

## Private service
After ./ops/replicate.sh on a fresh checkout, run ./ops/install-local.sh as the desktop user. Do not run it with sudo. The installer registers a per-user systemd service, started at login, listening on 127.0.0.1 port 3000. Stop any previous manual ./ops/serve.sh instance first. The local deployment uses .env and state/expanded.db. The Cora execution gate remains a separate editor action.

```bash
systemctl --user status eureka.service
systemctl --user restart eureka.service
systemctl --user disable --now eureka.service
```

These commands show status, restart and disable the service, respectively. For the local API use http://127.0.0.1:3000/api/docs. Health is at /healthz. Back up .env, state and the metadata store while the service is stopped. Keep the backup private.

## Temporary online preview
The preview uses a separate database, review state, reports and credentials under state/share. It starts with the bundled metadata and does not copy user submissions. ENABLE_CORA is off. Only use sample material here. Anyone holding the preview editor key can make changes to that preview. Keys are generated on the first launch in state/share/access.env. Never use your private workspace key on a preview URL.

With cloudflared installed, export CLOUDFLARED_BIN pointing to the executable. Run the following command in the project root for a transient session.

```bash
systemd-run --user --unit=eureka-preview --working-directory="$PWD" --setenv="CLOUDFLARED_BIN=$CLOUDFLARED_BIN" "$PWD/ops/share.sh"
```

The current URL is recorded in state/share/tunnel.log. Stop sharing with systemctl --user stop eureka-preview. Restarting the preview assigns a different address. It depends on this machine being awake, signed in and connected. A temporary tunnel is intended for testing. It has no uptime commitment. No paid resources are provisioned.
