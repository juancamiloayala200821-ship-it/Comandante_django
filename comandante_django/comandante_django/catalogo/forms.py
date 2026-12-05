from django import forms

from .models import Categoria, Producto, Proveedor


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['name', 'description', 'is_active']


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nit', 'name', 'contact_name', 'phone', 'email', 'address', 'is_active']


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['code', 'name', 'categoria', 'proveedor', 'purchase_price', 'sale_price',
                  'stock', 'min_stock', 'colors_available', 'materials',
                  'short_description', 'description', 'usage_description', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['categoria'].queryset = Categoria.objects.filter(is_active=True)
        self.fields['proveedor'].queryset = Proveedor.objects.filter(is_active=True)
        self.fields['categoria'].empty_label = 'Seleccionar...'
        self.fields['proveedor'].empty_label = 'Seleccionar...'
