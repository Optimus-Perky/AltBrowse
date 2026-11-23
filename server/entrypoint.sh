#!/bin/sh
# AltBrowse sync server entrypoint. Starts as root only to make /data writable for the server's own user
# (uid 10001), then drops to that user for good. Why: docker-compose bind-mounts ./data, and on a Linux
# host Docker creates a missing ./data owned by root, so a non-root server can't create its database
# ("could not open /data/browsecraft.db"). Docker Desktop on Mac/Windows hides this.
# If the container is started as another user (compose `user:`), it runs as that user and leaves /data alone.
set -e
if [ "$(id -u)" = 0 ]; then
    uid=$(id -u altbrowse); gid=$(id -g altbrowse)
    mkdir -p /data
    # Only the top level, only what isn't ours already: the folder itself, the database (+ -wal/-shm),
    # and files people drop in for domain sign-in (keytab, bind password, CA). Never recursive.
    find /data -maxdepth 1 ! -user "$uid" -exec chown "$uid:$gid" {} +
    exec setpriv --reuid="$uid" --regid="$gid" --init-groups -- altbrowse-server "$@"
fi
exec altbrowse-server "$@"
