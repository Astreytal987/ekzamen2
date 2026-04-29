from .roles import can_create_orders, can_manage_orders, can_manage_products, get_role_label, get_user_role


def current_user_role(request):
    role = get_user_role(request.user)
    return {
        'current_user_role': role,
        'current_user_role_label': get_role_label(role),
        'can_manage_products': can_manage_products(role),
        'can_manage_orders': can_manage_orders(role),
        'can_create_orders': can_create_orders(role),
    }
