ARG WINEBOT_BASE
FROM ${WINEBOT_BASE}
USER root
RUN set -eu; \
    . /etc/os-release; test "${VERSION_CODENAME:-}" = trixie; \
    dpkg --add-architecture i386; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl gnupg; \
    curl -fsSL https://dl.winehq.org/wine-builds/winehq.key -o /tmp/winehq.key; \
    test "$(gpg --show-keys --with-colons /tmp/winehq.key | awk -F: '$1=="fpr" {print $10; exit}')" = D43F640145369C51D786DDEA76F1A20FF987672F; \
    gpg --dearmor -o /usr/share/keyrings/winehq-archive.gpg /tmp/winehq.key; \
    printf '%s\n' 'deb [arch=amd64,i386 signed-by=/usr/share/keyrings/winehq-archive.gpg] https://dl.winehq.org/wine-builds/debian/ trixie main' > /etc/apt/sources.list.d/winehq.list; \
    apt-get update; \
    version=$(apt-cache madison winehq-stable | awk '$3 ~ /^11\.0/ {print $3; exit}'); \
    test -n "$version"; \
    apt-get remove -y wine wine64 wine32 libwine libwine:i386; \
    apt-get install -y --install-recommends "winehq-stable=$version"; \
    wine --version | grep -E '^wine-11\.0($|[^0-9])'; \
    rm -rf /var/lib/apt/lists/* /tmp/winehq.key
# Refresh WineBot's prewarmed prefix under the selected Wine version.
USER winebot
RUN set -eu; \
    Xvfb :95 -screen 0 1280x720x24 >/tmp/kingcom-xvfb.log 2>&1 & \
    xvfb=$!; trap 'kill "$xvfb" 2>/dev/null || true' EXIT; \
    export DISPLAY=:95 WINEPREFIX=/opt/winebot/prefix-template \
      WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='; \
    timeout 150 wineboot -u; \
    timeout 30 wineserver -w || { wineserver -k; timeout 15 wineserver -w; }; \
    test -f "$WINEPREFIX/system.reg"
USER root
