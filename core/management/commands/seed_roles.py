from __future__ import annotations

from django.core.management.base import BaseCommand

from core.models import Role


class Command(BaseCommand):
    help = 'Create default roles (GD, MANAGER, ANALYST, AGENT)'

    def handle(self, *args, **options):
        for name in [Role.Name.GD, Role.Name.MANAGER, Role.Name.ANALYST, Role.Name.AGENT]:
            Role.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS('Default roles seeded.'))
