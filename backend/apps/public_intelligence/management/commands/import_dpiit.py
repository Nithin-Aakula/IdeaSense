from django.core.management.base import BaseCommand
from workers.ingestion.dpiit_importer import DPIITImporter

class Command(BaseCommand):
    help = "Import DPIIT recognized startup records from CSV or Excel file."

    def add_arguments(self, parser):
        parser.add_argument('--file', type=str, default="DPIIT info .csv", help="Path to DPIIT file")
        parser.add_argument('--limit', type=int, default=500, help="Limit number of records to import (default: 500)")
        parser.add_argument('--all', action='store_true', help="Import all records without limit")

    def handle(self, *args, **options):
        file_path = options['file']
        limit = None if options['all'] else options['limit']

        self.stdout.write(f"Starting DPIIT import from: {file_path} (limit={limit})...")
        importer = DPIITImporter(file_path=file_path)
        count = importer.import_records(limit=limit)
        self.stdout.write(self.style.SUCCESS(f"Successfully imported {count} DPIIT startup records."))
