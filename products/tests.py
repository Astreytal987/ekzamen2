from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from orders.models import Order, OrderItem, OrderStatus, PickupPoint
from .models import Category, Manufacturer, Product, Supplier, Unit


class ProductAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username='admin', password='pass')
        cls.client_user = User.objects.create_user(username='client', password='pass')
        cls.category = Category.objects.create(name='Учебники')
        cls.manufacturer = Manufacturer.objects.create(name='Издательство')
        cls.supplier = Supplier.objects.create(name='Поставщик')
        cls.unit = Unit.objects.create(name='Штука', abbreviation='шт')
        cls.product = Product.objects.create(
            name='Python для начинающих',
            category=cls.category,
            manufacturer=cls.manufacturer,
            supplier=cls.supplier,
            unit=cls.unit,
            price=Decimal('100.00'),
            quantity=5,
        )

    def test_client_cannot_open_product_create(self):
        self.client.force_login(self.client_user)

        response = self.client.get(reverse('products:product_create'))

        self.assertRedirects(response, reverse('products:product_list'))

    def test_product_used_in_order_is_not_deleted(self):
        status, _ = OrderStatus.objects.get_or_create(name='Новый')
        pickup_point, _ = PickupPoint.objects.get_or_create(address='Пункт выдачи')
        order = Order.objects.create(customer=self.client_user, status=status, pickup_point=pickup_point)
        OrderItem.objects.create(order=order, product=self.product, quantity=1, price=self.product.final_price)

        self.client.force_login(self.admin)
        response = self.client.post(reverse('products:product_delete', args=[self.product.pk]))

        self.assertRedirects(response, reverse('products:product_list'))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
