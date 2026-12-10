#!/bin/bash

set -o errexit
set -o pipefail
set -o nounset

# Compile translation messages (only if there are .po files to compile) before
# starting.
if find /app -name '*.po' -print -quit | grep -q .; then
    python /app/manage.py compilemessages
fi

# Only the web/backend service needs to collect static files. The Celery worker
# and beat services share the same /app volume, and running `collectstatic`
# concurrently from several containers races and corrupts the target directory
# (causing the worker to crash on startup).
case "${1:-}" in
    *celery*)
        ;;
    *)
        python /app/manage.py collectstatic --noinput
        ;;
esac

# Database connection settings (project uses DB_* variables, see config/settings/base.py).
DB_NAME="${DB_NAME:-custom_form}"
DB_USER="${DB_USER:-form_user}"
DB_PASSWORD="${DB_PASSWORD:-devpassword}"
DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-5432}"

python << END
import sys
import time

import psycopg2
suggest_unrecoverable_after = 30
start = time.time()


while True:
    try:
        psycopg2.connect(
            dbname="${DB_NAME}",
            user="${DB_USER}",
            password="${DB_PASSWORD}",
            host="${DB_HOST}",
            port="${DB_PORT}",
        )
        break
    except psycopg2.OperationalError as error:
        sys.stderr.write("Waiting for PostgreSQL to become available...\n")

        if time.time() - start > suggest_unrecoverable_after:
            sys.stderr.write("  This is taking longer than expected. The following exception may be indicative of an unrecoverable error: '{}'\n".format(error))

    time.sleep(1)
END

>&2 echo 'PostgreSQL is available'

exec "$@"
