from django.core.management.base import BaseCommand

from resources.search import rebuild_index


class Command(BaseCommand):
    help = "Build or rebuild the FAISS semantic index for academic resources."

    def handle(self, *args, **options):
        count = rebuild_index()
        self.stdout.write(self.style.SUCCESS(f"Indexed {count} academic resource(s)."))
