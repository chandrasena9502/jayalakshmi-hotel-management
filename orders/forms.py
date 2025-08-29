from django import forms
from django.core.validators import RegexValidator
from .models import Order

class OrderForm(forms.ModelForm):
    phone_validator = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
    )

    class Meta:
        model = Order
        fields = [
            'customer_name', 'customer_phone', 'table_number',
            'room_number', 'special_instructions'
        ]

        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your full name',
                'required': True
            }),
            'customer_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+91XXXXXXXXXX',
                'required': True
            }),
            'table_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Table Number (if dining in)',
            }),
            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Room Number (if staying at hotel)',
            }),
            'special_instructions': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Any special dietary requirements or cooking instructions...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer_name'].required = True
        self.fields['customer_phone'].required = True
        self.fields['customer_phone'].validators.append(self.phone_validator)
        
        # Add helpful labels
        self.fields['customer_name'].label = 'Full Name'
        self.fields['customer_phone'].label = 'Phone Number'
        self.fields['table_number'].label = 'Table Number (Optional)'
        self.fields['room_number'].label = 'Room Number (Optional)'
        self.fields['special_instructions'].label = 'Special Instructions (Optional)'

    def clean_customer_phone(self):
        phone = self.cleaned_data.get('customer_phone')
        if phone and not phone.replace('+', '').replace(' ', '').isdigit():
            raise forms.ValidationError('Phone number should contain only digits and optional + sign')
        return phone

    def clean(self):
        cleaned_data = super().clean()
        table_number = cleaned_data.get('table_number')
        room_number = cleaned_data.get('room_number')
        
        if not table_number and not room_number:
            # Optional: You might want at least one location identifier
            pass
        
        return cleaned_data
