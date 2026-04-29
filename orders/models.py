from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class OrderStatus(models.Model):
    name = models.CharField(max_length=50, unique=True, verbose_name='Название статуса')

    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'
        ordering = ['name']

    def __str__(self):
        return self.name


class PickupPoint(models.Model):
    address = models.CharField(max_length=300, unique=True, verbose_name='Адрес пункта выдачи')

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'
        ordering = ['address']

    def __str__(self):
        return self.address


class Order(models.Model):
    order_number = models.CharField(max_length=50, unique=True, blank=True, verbose_name='Номер заказа')
    order_date = models.DateTimeField(default=timezone.now, verbose_name='Дата заказа')
    delivery_date = models.DateTimeField(blank=True, null=True, verbose_name='Дата выдачи')
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Клиент',
    )
    status = models.ForeignKey(OrderStatus, on_delete=models.PROTECT, verbose_name='Статус')
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.PROTECT, verbose_name='Пункт выдачи')
    comment = models.TextField(blank=True, verbose_name='Комментарий')

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-order_date', '-id']

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            date_part = timezone.localdate().strftime('%Y%m%d')
            self.order_number = f'ORD-{date_part}-{uuid4().hex[:6].upper()}'
        super().save(*args, **kwargs)

    @property
    def total_price(self):
        return sum((item.line_total for item in self.items.all()), Decimal('0.00'))

    @property
    def total_quantity(self):
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT, verbose_name='Книга')
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name='Количество')
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Цена на момент заказа',
    )

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'
        unique_together = ['order', 'product']
        ordering = ['product__name']

    def __str__(self):
        return f'{self.product} x {self.quantity}'

    @property
    def line_total(self):
        return self.price * self.quantity
