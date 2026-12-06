#!/usr/bin/env bash
# Build the Moonlight Qt .deb for Debian 13 (trixie) amd64 with the upstream
# packaging recipe (github.com/cgutman/moonlight-packaging, target amd64/trixie).
#
# Upstream builds this target in CI but does not publish amd64 packages, so we run
# the same recipe locally. Requirements: git and Docker with buildx. Runs natively
# on an x86-64 Linux machine; on Apple Silicon it works through emulation but is slow.
#
#   scripts/build-moonlight-deb.sh
#   MOONLIGHT_REF=v6.2.0 scripts/build-moonlight-deb.sh
#
# Output: artifacts/moonlight-qt_<version>-<rev>_amd64.deb and its SHA-256.
set -euo pipefail

MOONLIGHT_REF="${MOONLIGHT_REF:-v6.2.0}"
PACKAGING_REPO="${PACKAGING_REPO:-https://github.com/cgutman/moonlight-packaging.git}"
# Pinned packaging commit (2026-11-20) that carries debian/changelog 6.2.0-1.
PACKAGING_COMMIT="${PACKAGING_COMMIT:-b41279f26a8537229071a098767572b4226708c4}"

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work_dir="${WORK_DIR:-$repo_root/.build/moonlight-packaging}"
out_dir="${OUT_DIR:-$repo_root/artifacts}"
image_tag="moonlightos/moonlight-packaging:amd64-trixie-${PACKAGING_COMMIT:0:12}"

for tool in git docker; do
    command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done

if [[ ! -d "$work_dir/.git" ]]; then
    mkdir -p "$(dirname "$work_dir")"
    git clone "$PACKAGING_REPO" "$work_dir"
fi
git -C "$work_dir" fetch --quiet origin
git -C "$work_dir" checkout --quiet --detach "$PACKAGING_COMMIT"
# Only the submodules that Dockerfile.amd64.trixie copies into the image.
git -C "$work_dir" submodule update --init --recursive FFmpeg SDL2 SDL_ttf dav1d

echo "==> Building build image ${image_tag}"
docker buildx build --platform linux/amd64 --load \
    -f "$work_dir/Dockerfile.amd64.trixie" -t "$image_tag" "$work_dir"

build_out="$(mktemp -d)"
trap 'rm -rf "$build_out"' EXIT

echo "==> Building Moonlight Qt ${MOONLIGHT_REF}"
docker run --rm --platform linux/amd64 \
    --mount "type=bind,source=$build_out,target=/out" \
    --mount "type=bind,source=$work_dir/debian,target=/opt/debian,readonly" \
    -e COMMIT="$MOONLIGHT_REF" \
    "$image_tag"

mkdir -p "$out_dir"
shopt -s nullglob
debs=("$build_out"/moonlight-qt_*_amd64.deb)
if [[ ${#debs[@]} -ne 1 ]]; then
    echo "Expected exactly one moonlight-qt_*_amd64.deb, found ${#debs[@]}:" >&2
    ls -l "$build_out" >&2
    exit 1
fi
cp "${debs[0]}" "$out_dir/"
deb="$out_dir/$(basename "${debs[0]}")"

if command -v sha256sum >/dev/null; then
    sum="$(sha256sum "$deb" | cut -d' ' -f1)"
else
    sum="$(shasum -a 256 "$deb" | cut -d' ' -f1)"
fi

cat <<SUMMARY

Built: $deb
SHA-256: $sum

Put this in ansible/inventory/group_vars/moonlight_clients.yml:
  moonlight_deb_sha256: "$sum"
SUMMARY
