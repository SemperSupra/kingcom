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
