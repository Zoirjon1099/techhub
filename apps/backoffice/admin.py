"""Bo'limlarning admin sinflari uchun umumiy asos (bu modulda model ro'yxatdan o'tkazilmaydi)."""

from django import forms
from django.contrib import admin
from django.db import models
from django.views.i18n import JavaScriptCatalog

from .widgets import ImageInput, LocalDateTimeInput, MoneyInput

admin.site.site_header = 'TechHub'
admin.site.site_title = 'TechHub boshqaruvi'
admin.site.index_title = 'Bosh sahifa'
# Admin JavaScript matnlari shu ilovaning djangojs.po faylidan ham olinadi
admin.site.i18n_javascript = lambda request, extra_context=None: JavaScriptCatalog.as_view(
    packages=['django.contrib.admin', 'apps.backoffice']
)(request)
admin.site.enable_nav_sidebar = False  # menyuni base_site.html o'zi chizadi


class TabsFilter(admin.ChoicesFieldListFilter):
    """Variantlarni ro'yxat tepasida yorliqlar qilib ko'rsatadi."""

    template = 'backoffice/status_tabs.html'
    as_tabs = True


class TechHubModelAdmin(admin.ModelAdmin):
    show_facets = admin.ShowFacets.ALWAYS  # filtrlarda soni ham ko'rinadi
    search_hint = 'Qidirish'
    empty_value_display = "Yo'q"
    money_fields = ()
    formfield_overrides = {
        models.ImageField: {'widget': ImageInput},
        # Bitta maydonli sana-vaqt: telefonda o'z tanlagichi ochiladi
        models.DateTimeField: {
            'form_class': forms.DateTimeField,
            'widget': LocalDateTimeInput,
        },
    }

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in self.money_fields:
            kwargs['widget'] = MoneyInput
        return super().formfield_for_dbfield(db_field, request, **kwargs)
