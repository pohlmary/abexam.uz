from datetime import datetime
from zoneinfo import ZoneInfo

from django.db import migrations, models

# Yangi yil aksiyasi: 14-yanvar 2027 oxirigacha AB Premium hammaga bepul.
NEW_YEAR_PROMO_END = datetime(2027, 1, 15, tzinfo=ZoneInfo('Asia/Tashkent'))


def start_new_year_promo(apps, schema_editor):
    SiteSettings = apps.get_model('core', 'SiteSettings')
    User = apps.get_model('users', 'User')
    # Only on a live site (it has users); a fresh test database starts
    # without the promo.  The settings row is normally created lazily.
    if not User.objects.exists():
        return
    settings_obj, _ = SiteSettings.objects.get_or_create(pk=1)
    if settings_obj.premium_free_until is None:
        settings_obj.premium_free_until = NEW_YEAR_PROMO_END
        settings_obj.save(update_fields=['premium_free_until'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0012_blockedip'),
        ('users', '0010_loginlog_latitude_loginlog_location_accuracy_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='sitesettings',
            name='premium_free_until',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(start_new_year_promo, migrations.RunPython.noop),
    ]
