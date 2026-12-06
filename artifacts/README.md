# artifacts/

Place the locally built Moonlight Qt package here, for example
`moonlight-qt_6.2.0-1_amd64.deb`. Files in this directory are ignored by Git.

Build it with `scripts/build-moonlight-deb.sh` and copy the printed SHA-256 into
`ansible/inventory/group_vars/moonlight_clients.yml` (`moonlight_deb_sha256`).
