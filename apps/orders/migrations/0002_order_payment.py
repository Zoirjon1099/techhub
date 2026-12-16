from django.db import migrations, models
from django.db.models import F


def move_to_paid_rule(apps, schema_editor):
    """Eski qoidada har bir buyurtma mahsulotni darhol ombordan olardi.

    Yakunlangan buyurtmalar to'langan deb olinadi, ularning mahsuloti sotilgan bo'lib qoladi.
    Hali yakunlanmaganlarining to'lovi noma'lum: mahsuloti omborga qaytadi, to'lov panelda
    qabul qilinganda yana ayriladi.
    """
    Order = apps.get_model('orders', 'Order')
    OrderItem = apps.get_model('orders', 'OrderItem')
    Item = apps.get_model('menu', 'Item')

    Order.objects.filter(status='completed').update(paid_at=F('updated_at'))
    waiting = OrderItem.objects.filter(
        order__status__in=('new', 'confirmed', 'in_progress'), item__item_type='product'
    )
    for item_id, quantity in waiting.values_list('item_id', 'quantity'):
        Item.objects.filter(pk=item_id).update(stock_quantity=F('stock_quantity') + quantity)


class Migration(migrations.Migration):

    dependencies = [
        ('menu', '0001_initial'),
        ('orders', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='paid_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="To'lov qabul qilingan vaqt"),
        ),
        migrations.AddField(
            model_name='order',
            name='payment_method',
            field=models.CharField(blank=True, choices=[('cash', 'Naqd'), ('card', 'Karta orqali')], db_default='', default='', max_length=20, verbose_name="To'lov usuli"),
        ),
        migrations.RunPython(move_to_paid_rule, migrations.RunPython.noop),
    ]
