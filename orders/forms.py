from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory

from accounts.roles import ROLE_ADMIN, ROLE_MANAGER
from .models import Order, OrderItem


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['customer', 'status', 'pickup_point', 'delivery_date', 'comment']
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'pickup_point': forms.Select(attrs={'class': 'form-select'}),
            'delivery_date': forms.DateTimeInput(
                attrs={'class': 'form-control', 'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, role=None, **kwargs):
        super().__init__(*args, **kwargs)
        manager_roles = {ROLE_MANAGER, ROLE_ADMIN}

        if role in manager_roles:
            User = get_user_model()
            self.fields['customer'].queryset = User.objects.filter(is_active=True).order_by('username')
            self.fields['delivery_date'].input_formats = ['%Y-%m-%dT%H:%M']
        else:
            self.fields.pop('customer')
            self.fields.pop('status')
            self.fields.pop('delivery_date')


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class RequiredOrderItemFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        has_item = False

        for form in self.forms:
            if not hasattr(form, 'cleaned_data') or form.cleaned_data.get('DELETE'):
                continue

            product = form.cleaned_data.get('product')
            quantity = form.cleaned_data.get('quantity')
            if product and quantity:
                has_item = True
                if quantity > product.quantity:
                    form.add_error('quantity', f'На складе доступно только {product.quantity} экз.')

        if not has_item:
            raise ValidationError('Добавьте в заказ хотя бы одну книгу.')


OrderItemFormSet = inlineformset_factory(
    Order,
    OrderItem,
    form=OrderItemForm,
    formset=RequiredOrderItemFormSet,
    extra=1,
    can_delete=True,
)
