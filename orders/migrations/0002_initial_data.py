from django.db import migrations


STATUSES = ['Новый', 'В обработке', 'Готов к выдаче', 'Выдан', 'Отменен']
PICKUP_POINTS = [
    'Главный пункт выдачи, ул. Книжная, 1',
    'Пункт выдачи в центре, пр. Студенческий, 12',
]


def seed_reference_data(apps, schema_editor):
    OrderStatus = apps.get_model('orders', 'OrderStatus')
    PickupPoint = apps.get_model('orders', 'PickupPoint')

    for status in STATUSES:
        OrderStatus.objects.get_or_create(name=status)
    for address in PICKUP_POINTS:
        PickupPoint.objects.get_or_create(address=address)


def remove_reference_data(apps, schema_editor):
    OrderStatus = apps.get_model('orders', 'OrderStatus')
    PickupPoint = apps.get_model('orders', 'PickupPoint')

    OrderStatus.objects.filter(name__in=STATUSES).delete()
    PickupPoint.objects.filter(address__in=PICKUP_POINTS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_reference_data, remove_reference_data),
    ]
