from django.db import migrations, models


def reset_to_light(apps, schema_editor):
    # The app never sent a theme before, so every stored 'dark' is just the
    # old default while users actually saw the light theme.
    apps.get_model('accounts', 'Settings').objects.update(theme='light')


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_userdeleterequest'),
    ]

    operations = [
        migrations.AlterField(
            model_name='settings',
            name='theme',
            field=models.CharField(choices=[('dark', 'Dark'), ('light', 'Light')], default='light', max_length=20),
        ),
        migrations.RunPython(reset_to_light, migrations.RunPython.noop),
    ]
