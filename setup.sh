#!/bin/bash
# Stop the build at the first failing step, so a deploy whose migrations failed
# never goes live against a database that is missing its tables.
set -euo pipefail

# install dependancies
pip install setuptools
pip install -r requirements.txt

if [ -z "${DATABASE_URL:-}" ]; then
    echo "WARNING: DATABASE_URL is not set during the build - migrations below will NOT reach the live database." >&2
fi

# Run django commands
python manage.py makemigrations
python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
