# Generated migration for ai app

from django.db import migrations
import pgvector.django


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('core', '0001_initial'),
        ('ingest', '0001_initial'),
    ]

    operations = [
        # Enable pgvector extension
        migrations.RunSQL(
            sql='CREATE EXTENSION IF NOT EXISTS vector;',
            reverse_sql='DROP EXTENSION IF EXISTS vector;'
        ),
    ]
