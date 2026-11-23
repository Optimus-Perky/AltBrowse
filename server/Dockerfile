# AltBrowse (BrowseCraft until 20 Nov 2026) sync server. Build: docker build -t altbrowse-server server/
# BROWSECRAFT_* settings and /data/browsecraft.db keep their names: an existing server carries on.
FROM rust:1-slim-trixie AS build
# MIT Kerberos (GSSAPI) for single sign-on.
RUN apt-get update && apt-get install -y --no-install-recommends libkrb5-dev && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY Cargo.toml clippy.toml ./
COPY src ./src
RUN cargo build --release --locked 2>/dev/null || cargo build --release

FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgssapi-krb5-2 ca-certificates && rm -rf /var/lib/apt/lists/*
RUN useradd --system --uid 10001 --home /data altbrowse && mkdir -p /data && chown altbrowse /data
COPY --from=build /src/target/release/altbrowse-server /usr/local/bin/altbrowse-server
# Starts as root just long enough to make a root-owned bind-mounted /data writable, then runs as altbrowse.
COPY entrypoint.sh /usr/local/bin/altbrowse-entrypoint
RUN chmod 755 /usr/local/bin/altbrowse-entrypoint
ENV BROWSECRAFT_DB=/data/browsecraft.db BROWSECRAFT_LISTEN=0.0.0.0:8295 KRB5RCACHEDIR=/data
VOLUME /data
EXPOSE 8295
ENTRYPOINT ["altbrowse-entrypoint"]
CMD ["serve"]
