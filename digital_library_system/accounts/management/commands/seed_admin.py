import os

from django.core.management.base import BaseCommand, CommandError

from accounts.models import User


class Command(BaseCommand):
    help = "Create or update the assigned administrator account from environment variables."

    def handle(self, *args, **options):
        username = os.getenv("ADMIN_MATRIC", "").strip()
        password = os.getenv("ADMIN_PASSWORD", "").strip()
        name = os.getenv("ADMIN_NAME", "System Administrator").strip()
        if not username or not password or password == "change-this-admin-password":
            raise CommandError("Set ADMIN_MATRIC and a non-default ADMIN_PASSWORD before seeding the administrator.")
        first_name, _, last_name = name.partition(" ")
        admin, created = User.objects.get_or_create(username=username, defaults={"role": User.Role.ADMINISTRATOR})
        admin.role = User.Role.ADMINISTRATOR
        admin.first_name = first_name
        admin.last_name = last_name
        admin.set_password(password)
        admin.is_active = True
        admin.save()
        action = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{action} administrator account '{username}'."))
