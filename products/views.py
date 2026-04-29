from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.db.models import ProtectedError
from django.core.paginator import Paginator
from accounts.roles import can_manage_products, get_user_role
from .models import Product, Supplier
from .forms import ProductForm


# /products?search="test user"
def product_list(request):
    """Список книг в каталоге с учётом роли пользователя"""
    user_role = get_user_role(request.user)

    # Базовый queryset
    products = Product.objects.select_related('category', 'manufacturer', 'supplier', 'unit')

    # Фильтры и поиск доступны только администратору
    if user_role == 'admin':
        # Поиск
        search_query = request.GET.get('search', '')
        if search_query:
            products = products.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(category__name__icontains=search_query) |
                Q(manufacturer__name__icontains=search_query) |
                Q(supplier__name__icontains=search_query) |
                Q(unit__name__icontains=search_query)
            )

        # Фильтр по поставщику
        supplier_filter = request.GET.get('supplier', '')
        if supplier_filter:
            products = products.filter(supplier_id=supplier_filter)

        # Сортировка
        sort_by = request.GET.get('sort', 'name')
        sort_options = {
            'name': 'name',
            'quantity_asc': 'quantity',
            'quantity_desc': '-quantity',
        }
        products = products.order_by(sort_options.get(sort_by, 'name'), 'id')

        suppliers = Supplier.objects.all()
    else:
        suppliers = None
        search_query = ''
        supplier_filter = ''
        sort_by = 'name'

    if user_role != 'admin':
        products = products.order_by('name')

    # Пагинация
    paginator = Paginator(products, 10)  # 10 позиций на страницу
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'user_role': user_role,
        'suppliers': suppliers,
        'search_query': search_query,
        'supplier_filter': supplier_filter,
        'sort_by': sort_by,
    }

    return render(request, 'products/product_list.html', context)


@login_required
def product_create(request):
    """Добавление новой книги (только для администраторов)"""
    if not can_manage_products(get_user_role(request.user)):
        messages.error(request, 'У вас нет прав для выполнения этого действия.')
        return redirect('products:product_list')

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Книга успешно добавлена в каталог.')
            return redirect('products:product_list')
    else:
        form = ProductForm()

    return render(request, 'products/product_form.html', {
        'form': form,
        'title': 'Добавить книгу',
        'user_role': get_user_role(request.user)
    })


@login_required
def product_update(request, pk):
    """Редактирование карточки книги (только для администраторов)"""
    if not can_manage_products(get_user_role(request.user)):
        messages.error(request, 'У вас нет прав для выполнения этого действия.')
        return redirect('products:product_list')

    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            old_image_name = product.image.name if product.image else ''
            updated_product = form.save()
            if old_image_name and 'image' in request.FILES and old_image_name != updated_product.image.name:
                updated_product.image.storage.delete(old_image_name)
            messages.success(request, 'Книга успешно обновлена.')
            return redirect('products:product_list')
    else:
        form = ProductForm(instance=product)

    return render(request, 'products/product_form.html', {
        'form': form,
        'product': product,
        'title': 'Редактировать книгу',
        'user_role': get_user_role(request.user)
    })


@login_required
def product_delete(request, pk):
    """Удаление книги из каталога (только для администраторов)"""
    if not can_manage_products(get_user_role(request.user)):
        messages.error(request, 'У вас нет прав для выполнения этого действия.')
        return redirect('products:product_list')

    product = get_object_or_404(Product, pk=pk)

    # Проверка связи с заказами отключена, так как модуль заказов удален из стартовой версии.

    if request.method == 'POST':
        image = product.image
        try:
            product.delete()
        except ProtectedError:
            messages.error(request, 'Нельзя удалить книгу, которая уже используется в заказах.')
            return redirect('products:product_list')
        if image:
            image.delete(save=False)
        messages.success(request, 'Книга успешно удалена из каталога.')
        return redirect('products:product_list')

    return render(request, 'products/product_confirm_delete.html', {
        'product': product,
        'user_role': get_user_role(request.user)
    })
