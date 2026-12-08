#!/usr/bin/env bash
# Capture the real OVITO Basic window on a private virtual display.
set -euo pipefail
cd "$(dirname "$0")/.."
tools_dir=${MATERIALS_TOOLS_DIR:-/workspace/materials-tools}
tmp=$(mktemp -d)
export XDG_CONFIG_HOME="$tmp/config" LIBGL_ALWAYS_SOFTWARE=1
unset QT_QPA_PLATFORM
"$tools_dir/sysroot/usr/bin/Xvfb" -displayfd 3 -screen 0 1280x900x24 -nolisten tcp \
    3>"$tmp/display" >"$tmp/xvfb.log" 2>&1 &
display_pid=$!
app_pid=
cleanup() {
    if [[ -n "$app_pid" ]]; then kill "$app_pid" 2>/dev/null || true; fi
    kill "$display_pid" 2>/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
for attempt in {1..40}; do [[ -s "$tmp/display" ]] && break; sleep .2; done
export DISPLAY=":$(cat "$tmp/display")"
xdo() {
    LD_LIBRARY_PATH="$tools_dir/sysroot/usr/lib/x86_64-linux-gnu" \
        "$tools_dir/sysroot/usr/bin/xdotool" "$@"
}
mkdir -p report/figures/ovito-gui
for source in results/ovito-views/*.xyz; do
    output="report/figures/ovito-gui/$(basename "$source" .xyz).png"
    "$(readlink -f "$tools_dir/bin/ovito")" --nthreads 2 "$PWD/$source" >"$tmp/ovito.log" 2>&1 &
    app_pid=$!
    main=
    for attempt in {1..80}; do
        if ! kill -0 "$app_pid"; then cat "$tmp/ovito.log"; exit 1; fi
        dialog=$(xdo search --onlyvisible --name '^GPU Adapter Selection$' 2>/dev/null | head -1 || true)
        if [[ -n "$dialog" ]]; then xdo mousemove --window "$dialog" 384 202 click 1; fi
        main=$(xdo search --onlyvisible --name 'OVITO Basic - v' 2>/dev/null | head -1 || true)
        if [[ -n "$main" && -z "$dialog" ]] &&
            [[ $(xwininfo -id "$main" -tree | grep -c '"Ovito"' || true) -ge 4 ]]; then
            break
        fi
        sleep .25
    done
    [[ "$attempt" -lt 80 ]]
    xdo windowsize "$main" 1180 800
    xdo mousemove 1250 870
    sleep 1
    import -window "$main" "$output"
    import -window "$main" -crop 415x299+422+380 "${output%.png}-perspective.png"
    printf '%s\n' "$output"
    kill "$app_pid"
    wait "$app_pid" 2>/dev/null || true
    app_pid=
done
