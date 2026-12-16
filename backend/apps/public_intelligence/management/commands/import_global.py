from django.core.management.base import BaseCommand
from workers.ingestion.global_importer import GlobalInnovationsImporter

class Command(BaseCommand):
    help = "Import global innovation records and research initiatives."

    def handle(self, *args, **options):
        self.stdout.write("Seeding global innovation records...")
        importer = GlobalInnovationsImporter()
        count = importer.import_records()
        self.stdout.write(self.style.SUCCESS(f"Successfully processed global innovations ({count} new records added)."))
