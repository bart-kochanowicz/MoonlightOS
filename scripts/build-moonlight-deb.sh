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
#   scripts/build-moonlight-deb.sh --overlay-only   # prepare debian/ with the patches, no build
#
# MoonlightOS patches: the recipe's debian/ directory is copied to an overlay that gets
# packaging/moonlight-qt/patches/ as debian/patches/ (quilt, applied by debuild, which fails if a
# patch does not apply) and a changelog entry for <recipe revision> -> MOONLIGHTOS_REVISION.
# See docs/moonlight-qt-on-debian.md.
#
# Output: artifacts/moonlight-qt_<version>-<rev>_amd64.deb and its SHA-256.
set -euo pipefail

MOONLIGHT_REF="${MOONLIGHT_REF:-v6.2.0}"
PACKAGING_REPO="${PACKAGING_REPO:-https://github.com/cgutman/moonlight-packaging.git}"
# Pinned packaging commit (2026-11-20) that carries debian/changelog 6.2.0-1.
PACKAGING_COMMIT="${PACKAGING_COMMIT:-b41279f26a8537229071a098767572b4226708c4}"

# Debian revision of the patched package; raise the number with every patch change.
MOONLIGHTOS_REVISION="${MOONLIGHTOS_REVISION:-1moonlightos2}"

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
patch_dir="$repo_root/packaging/moonlight-qt/patches"
overlay_only=false
if [[ ${1:-} == --overlay-only ]]; then
    overlay_only=true
fi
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

echo "==> Preparing debian/ with the MoonlightOS patches"
overlay="$(mktemp -d)"
cp -R "$work_dir/debian" "$overlay/debian"
mkdir -p "$overlay/debian/patches"
cp "$patch_dir"/* "$overlay/debian/patches/"
# First line of the recipe's changelog: "moonlight-qt (6.2.0-1) UNRELEASED; urgency=low".
upstream_version="$(head -n 1 "$overlay/debian/changelog" | sed -E 's/^moonlight-qt \(([^-)]+)-[^)]*\).*/\1/')"
{
    printf 'moonlight-qt (%s-%s) UNRELEASED; urgency=low\n\n' "$upstream_version" "$MOONLIGHTOS_REVISION"
    while read -r patch; do
        [[ -n $patch ]] && printf '  * MoonlightOS: %s\n' "$patch"
    done < "$patch_dir/series"
    # A fixed date keeps the package the same between builds of the same patches.
    printf '\n -- MoonlightOS <moonlightos@localhost>  Wed, 09 Dec 2026 00:00:00 +0000\n\n'
    cat "$work_dir/debian/changelog"
} > "$overlay/debian/changelog"
echo "Version: ${upstream_version}-${MOONLIGHTOS_REVISION}; patches: $(tr '\n' ' ' < "$patch_dir/series")"
if $overlay_only; then
    echo "Overlay left in ${overlay}/debian (not built)."
    exit 0
fi
trap 'rm -rf "$overlay"' EXIT

echo "==> Building build image ${image_tag}"
docker buildx build --platform linux/amd64 --load \
    -f "$work_dir/Dockerfile.amd64.trixie" -t "$image_tag" "$work_dir"

build_out="$(mktemp -d)"
trap 'rm -rf "$build_out" "$overlay"' EXIT

echo "==> Building Moonlight Qt ${MOONLIGHT_REF}"
docker run --rm --platform linux/amd64 \
    --mount "type=bind,source=$build_out,target=/out" \
    --mount "type=bind,source=$overlay/debian,target=/opt/debian,readonly" \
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
