from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


ROLE_GUEST = 'guest'
ROLE_CLIENT = 'client'
ROLE_MANAGER = 'manager'
ROLE_ADMIN = 'admin'

ROLE_LABELS = {
    ROLE_GUEST: 'Гость',
    ROLE_CLIENT: 'Клиент',
    ROLE_MANAGER: 'Менеджер',
    ROLE_ADMIN: 'Администратор',
}

ROLE_GROUP_ALIASES = {
    ROLE_ADMIN: {'admin', 'admins', 'administrator', 'administrators', 'администратор', 'администраторы'},
    ROLE_MANAGER: {'manager', 'managers', 'менеджер', 'менеджеры'},
    ROLE_CLIENT: {'client', 'clients', 'customer', 'customers', 'клиент', 'клиенты', 'покупатель', 'покупатели'},
}


def get_user_role(user):
    """Return one of guest/client/manager/admin for auth and UI checks."""
    if not user or not user.is_authenticated:
        return ROLE_GUEST
    if user.is_superuser:
        return ROLE_ADMIN

    group_names = {name.strip().lower() for name in user.groups.values_list('name', flat=True)}
    for role in (ROLE_ADMIN, ROLE_MANAGER, ROLE_CLIENT):
        if group_names & ROLE_GROUP_ALIASES[role]:
            return role

    if user.is_staff:
        return ROLE_MANAGER

    return ROLE_CLIENT


def get_role_label(role):
    return ROLE_LABELS.get(role, ROLE_LABELS[ROLE_GUEST])


def can_manage_products(role):
    return role == ROLE_ADMIN


def can_manage_orders(role):
    return role in {ROLE_MANAGER, ROLE_ADMIN}


def can_create_orders(role):
    return role in {ROLE_CLIENT, ROLE_MANAGER, ROLE_ADMIN}


def role_required(*allowed_roles):
    """Simple redirect-based role guard for protected views."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            role = get_user_role(request.user)
            if role == ROLE_GUEST:
                messages.error(request, 'Войдите в систему для доступа к этому разделу.')
                return redirect('accounts:login')
            if role not in allowed_roles:
                messages.error(request, 'У вас нет прав для выполнения этого действия.')
                return redirect('products:product_list')
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator
