from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem, Cart, CartItem

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_id', 'customer_name', 'customer_phone', 'status', 'payment_status', 
                   'total_amount', 'created_at', 'get_items_count')
    list_filter = ('status', 'payment_status', 'created_at', 'payment_method')
    search_fields = ('order_id', 'customer_name', 'customer_phone', 'customer__username')
    readonly_fields = ('order_id', 'created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_id', 'customer', 'status', 'total_amount')
        }),
        ('Customer Details', {
            'fields': ('customer_name', 'customer_phone', 'table_number', 'room_number', 'special_instructions')
        }),
        ('Payment Information', {
            'fields': ('payment_status', 'payment_method', 'transaction_id')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'estimated_delivery')
        }),
    )
    
    def get_items_count(self, obj):
        return obj.get_total_items()
    get_items_count.short_description = 'Items Count'

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'menu_item', 'quantity', 'price', 'get_total_price')
    list_filter = ('order__status', 'menu_item__category')
    search_fields = ('order__order_id', 'menu_item__name')
    
    def get_total_price(self, obj):
        return f"₹{obj.get_total_price()}"
    get_total_price.short_description = 'Total Price'

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'get_items_count', 'get_total_price', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    
    def get_items_count(self, obj):
        return obj.get_total_items()
    get_items_count.short_description = 'Items Count'

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('cart', 'menu_item', 'quantity', 'get_total_price', 'created_at')
    list_filter = ('menu_item__category', 'created_at')
    search_fields = ('cart__user__username', 'menu_item__name')
