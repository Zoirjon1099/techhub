from django.apps import AppConfig


class BackofficeConfig(AppConfig):
    """Admin panelning ko'rinishi. INSTALLED_APPS da django.contrib.admin dan OLDIN turishi shart."""

    name = 'apps.backoffice'
    verbose_name = 'Boshqaruv paneli'
