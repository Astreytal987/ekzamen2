from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from products.models import Category, Manufacturer, Product, Supplier, Unit
from .models import Order, OrderItem, OrderStatus, PickupPoint


class OrderPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client_group, _ = Group.objects.get_or_create(name='Клиенты')
        cls.manager_group, _ = Group.objects.get_or_create(name='Менеджеры')

        cls.client_user = User.objects.create_user(username='client', password='pass')
        cls.other_client = User.objects.create_user(username='other', password='pass')
        cls.manager = User.objects.create_user(username='manager', password='pass')
        cls.client_user.groups.add(cls.client_group)
        cls.other_client.groups.add(cls.client_group)
        cls.manager.groups.add(cls.manager_group)

        cls.status, _ = OrderStatus.objects.get_or_create(name='Новый')
        cls.pickup_point, _ = PickupPoint.objects.get_or_create(address='Главный пункт выдачи')

        cls.category = Category.objects.create(name='Учебники')
        cls.manufacturer = Manufacturer.objects.create(name='Издательство')
        cls.supplier = Supplier.objects.create(name='Поставщик')
        cls.unit = Unit.objects.create(name='Штука', abbreviation='шт')
        cls.product = Product.objects.create(
            name='Django на практике',
            category=cls.category,
            manufacturer=cls.manufacturer,
            supplier=cls.supplier,
            unit=cls.unit,
            price=Decimal('500.00'),
            quantity=10,
        )

        cls.client_order = Order.objects.create(
            customer=cls.client_user,
            status=cls.status,
            pickup_point=cls.pickup_point,
        )
        OrderItem.objects.create(
            order=cls.client_order,
            product=cls.product,
            quantity=1,
            price=cls.product.final_price,
        )

        cls.other_order = Order.objects.create(
            customer=cls.other_client,
            status=cls.status,
            pickup_point=cls.pickup_point,
        )
        OrderItem.objects.create(
            order=cls.other_order,
            product=cls.product,
            quantity=1,
            price=cls.product.final_price,
        )

    def test_guest_is_redirected_from_order_list(self):
        response = self.client.get(reverse('orders:order_list'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response['Location'])

    def test_client_sees_only_own_orders(self):
        self.client.force_login(self.client_user)

        response = self.client.get(reverse('orders:order_list'))

        self.assertContains(response, self.client_order.order_number)
        self.assertNotContains(response, self.other_order.order_number)

    def test_manager_sees_all_orders(self):
        self.client.force_login(self.manager)

        response = self.client.get(reverse('orders:order_list'))

        self.assertContains(response, self.client_order.order_number)
        self.assertContains(response, self.other_order.order_number)

    def test_client_cannot_update_other_customer_order(self):
        self.client.force_login(self.client_user)

        response = self.client.get(reverse('orders:order_update', args=[self.other_order.pk]))

        self.assertEqual(response.status_code, 404)

    def test_client_can_create_order(self):
        self.client.force_login(self.client_user)
        data = {
            'pickup_point': self.pickup_point.pk,
            'comment': 'Заберу вечером',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.product.pk,
            'items-0-quantity': '2',
        }

        response = self.client.post(reverse('orders:order_create'), data)

        self.assertRedirects(response, reverse('orders:order_list'))
        created_order = Order.objects.exclude(pk__in=[self.client_order.pk, self.other_order.pk]).get()
        self.assertEqual(created_order.customer, self.client_user)
        self.assertEqual(created_order.status.name, 'Новый')
        self.assertEqual(created_order.items.count(), 1)
        self.assertEqual(created_order.items.first().quantity, 2)
