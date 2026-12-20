import logging
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crypto_platform.settings')

application = get_wsgi_application()

logger = logging.getLogger(__name__)

# Arbitrary constant so concurrent cold starts take turns applying migrations.
_MIGRATION_LOCK_ID = 740_404_017


def _apply_pending_migrations():
    """Bring the live database up to date on cold start.

    The build step (setup.sh) also runs `migrate`, but only reaches the live
    database if DATABASE_URL is available at build time. This runs with the
    runtime DATABASE_URL, so new tables always exist before any request is
    served. When nothing is pending it costs one small query.
    """
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    try:
        executor = MigrationExecutor(connection)
        if not executor.migration_plan(executor.loader.graph.leaf_nodes()):
            return
        postgres = connection.vendor == 'postgresql'
        if postgres:
            with connection.cursor() as cursor:
                cursor.execute('SELECT pg_advisory_lock(%s)', [_MIGRATION_LOCK_ID])
        try:
            # migrate re-reads the plan under the lock, so a second cold start
            # that waited here finds nothing left to do.
            call_command('migrate', interactive=False, verbosity=1)
            logger.warning('Applied pending database migrations on startup.')
        finally:
            if postgres:
                with connection.cursor() as cursor:
                    cursor.execute('SELECT pg_advisory_unlock(%s)', [_MIGRATION_LOCK_ID])
    except Exception:
        logger.exception('Applying pending migrations on startup failed')


_apply_pending_migrations()

# Vercel expects 'app' variable
app = application
