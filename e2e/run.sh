#!/usr/bin/env bash
# End-to-end check: installs Appliance AutoNotify in the official Home Assistant image, with a pretend phone, smart plug
# and robot vacuum, and uses it through the browser. Needs Docker, Node and Google Chrome, and ports 8123 and 8999 free.
# Checks this checkout, or with VERSION set, that release from GitHub.
# OUT: folder for logs and screenshots. HA_VERSION: Home Assistant image tag.
# SUPERNOTIFY_VERSION: the companion its docs recommend, added part way through, by default the latest release.
set -euo pipefail
cd "$(dirname "$0")"
export DOMAIN=appliance_autonotify VERSION="${VERSION:-}" OUT="${OUT:-$PWD/out}" CONFIG
IMAGE="ghcr.io/home-assistant/home-assistant:${HA_VERSION:-stable}"
work=$(mktemp -d)
CONFIG="$work/ha"
cleanup() {
  docker logs ha > "$OUT/home-assistant.log" 2>&1 || true
  docker rm -f ha > /dev/null 2>&1 || true
  # Home Assistant's own files are root's
  docker run --rm -v "$work:/work" --entrypoint rm "$IMAGE" -rf /work/ha || true
  rm -rf "$work"
}
download() { # repo, path of the release, domain
  curl -fsSL --retry 3 -o "$work/$3.zip" "https://github.com/rhizomatics/$1/releases/$2/$3.zip"
  unzip -q "$work/$3.zip" -d "$CONFIG/custom_components/$3"
}
mkdir -p "$OUT" "$CONFIG/custom_components"
docker pull -q "$IMAGE"
trap cleanup EXIT
if [[ -n "$VERSION" ]]; then
  VERSION="v${VERSION#v}"
  download "$DOMAIN" "download/$VERSION" "$DOMAIN"
else
  cp -r "../custom_components/$DOMAIN" "$CONFIG/custom_components/"
  VERSION="v$(sed -n 's/.*"version": "\(.*\)".*/\1/p' "../custom_components/$DOMAIN/manifest.json")"
fi
# does nothing until it's set up
if [[ -n "${SUPERNOTIFY_VERSION:-}" ]]; then
  download supernotify "download/v${SUPERNOTIFY_VERSION#v}" supernotify
else
  download supernotify latest/download supernotify
fi

cat > "$CONFIG/configuration.yaml" <<YAML
default_config:
logger:
  default: warning
  logs:
    custom_components.$DOMAIN: debug
input_boolean:
  plug: {name: Pretend plug, initial: true}
input_select:
  robot: {name: Pretend robot, options: [docked, cleaning, returning]}
YAML
docker run -d --name ha --network host -e TZ=Europe/London -v "$CONFIG:/config" "$IMAGE" > /dev/null
# beside a copy of the check, as this repo has no Node packages of its own
cp check.mjs "$work/"
(cd "$work" && npm init -y > /dev/null && npm install --silent --no-audit --no-fund --ignore-scripts playwright-core@1.66.0)
node "$work/check.mjs"
