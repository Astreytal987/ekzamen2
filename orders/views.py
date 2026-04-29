from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.roles import can_create_orders, can_manage_orders, get_user_role
from .forms import OrderForm, OrderItemFormSet
from .models import Order, OrderStatus


ORDER_ITEMS_PREFIX = 'items'


def _default_status():
    status, _ = OrderStatus.objects.get_or_create(name='Новый')
    return status


def _available_orders_for(user):
    role = get_user_role(user)
    orders = Order.objects.select_related('customer', 'status', 'pickup_point').prefetch_related('items__product')
    if can_manage_orders(role):
        return orders
    return orders.filter(customer=user)


def _save_formset(formset):
    items = formset.save(commit=False)
    for deleted_item in formset.deleted_objects:
        deleted_item.delete()
    for item in items:
        item.price = item.product.final_price
        item.save()
    formset.save_m2m()


@login_required
def order_list(request):
    role = get_user_role(request.user)
    orders = _available_orders_for(request.user)
    statuses = OrderStatus.objects.all()

    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '').strip()

    if can_manage_orders(role):
        if search_query:
            orders = orders.filter(
                Q(order_number__icontains=search_query)
                | Q(customer__username__icontains=search_query)
                | Q(customer__first_name__icontains=search_query)
                | Q(customer__last_name__icontains=search_query)
            )
        if status_filter:
            orders = orders.filter(status_id=status_filter)
    else:
        search_query = ''
        status_filter = ''

    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'orders/order_list.html', {
        'page_obj': page_obj,
        'statuses': statuses,
        'search_query': search_query,
        'status_filter': status_filter,
        'user_role': role,
        'can_manage_orders': can_manage_orders(role),
        'can_create_orders': can_create_orders(role),
    })


@login_required
def order_create(request):
    role = get_user_role(request.user)
    if not can_create_orders(role):
        messages.error(request, 'У вас нет прав для создания заказа.')
        return redirect('products:product_list')

    order = Order()
    form = OrderForm(request.POST or None, instance=order, role=role)
    formset = OrderItemFormSet(request.POST or None, instance=order, prefix=ORDER_ITEMS_PREFIX)

    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            if not can_manage_orders(role):
                order.customer = request.user
                order.status = _default_status()
            elif not order.status_id:
                order.status = _default_status()
            order.save()
            formset.instance = order
            _save_formset(formset)
        messages.success(request, f'Заказ {order.order_number} успешно создан.')
        return redirect('orders:order_list')

    return render(request, 'orders/order_form.html', {
        'form': form,
        'formset': formset,
        'title': 'Создать заказ',
        'user_role': role,
    })


@login_required
def order_update(request, pk):
    role = get_user_role(request.user)
    order = get_object_or_404(_available_orders_for(request.user), pk=pk)

    form = OrderForm(request.POST or None, instance=order, role=role)
    formset = OrderItemFormSet(request.POST or None, instance=order, prefix=ORDER_ITEMS_PREFIX)

    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            if not can_manage_orders(role):
                order.customer = request.user
            order.save()
            _save_formset(formset)
        messages.success(request, f'Заказ {order.order_number} успешно обновлен.')
        return redirect('orders:order_list')

    return render(request, 'orders/order_form.html', {
        'form': form,
        'formset': formset,
        'order': order,
        'title': f'Редактировать заказ {order.order_number}',
        'user_role': role,
    })


@login_required
def order_delete(request, pk):
    role = get_user_role(request.user)
    order = get_object_or_404(_available_orders_for(request.user), pk=pk)

    if request.method == 'POST':
        order_number = order.order_number
        order.delete()
        messages.success(request, f'Заказ {order_number} удален.')
        return redirect('orders:order_list')

    return render(request, 'orders/order_confirm_delete.html', {
        'order': order,
        'user_role': role,
        'can_manage_orders': can_manage_orders(role),
    })
