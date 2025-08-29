from django.db import models
from django.contrib.auth.models import User
from menu.models import MenuItem
from django.urls import reverse
from decimal import Decimal
import uuid
import datetime

class Order(models.Model):
    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('preparing', 'Preparing'),
        ('ready', 'Ready'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('phonepe', 'PhonePe'),
        ('gpay', 'Google Pay'),
        ('paytm', 'Paytm'),
        ('upi', 'UPI'),
        ('card', 'Card'),
    ]

    order_id = models.CharField(max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    
    # Order details
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default='pending')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Customer info
    customer_name = models.CharField(max_length=100)
    customer_phone = models.CharField(max_length=15)
    table_number = models.CharField(max_length=10, blank=True)
    room_number = models.CharField(max_length=10, blank=True)
    special_instructions = models.TextField(blank=True)
    
    # Payment
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHODS, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    estimated_delivery = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', '-created_at']),
            models.Index(fields=['status', '-created_at']),
        ]

    def __str__(self):
        return f"Order #{self.order_id} - {self.customer_name}"

    def save(self, *args, **kwargs):
        if not self.order_id:
            self.order_id = self.generate_order_id()
        super().save(*args, **kwargs)

    def generate_order_id(self):
        now = datetime.datetime.now()
        return f"JLH{now.strftime('%Y%m%d')}{str(uuid.uuid4())[:6].upper()}"

    def get_total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    def get_absolute_url(self):
        return reverse('orders:order_detail', kwargs={'order_id': self.order_id})
    
    def get_subtotal(self):
        return sum(item.get_total_price() for item in self.items.all())
    
    def get_gst_amount(self):
        return self.get_subtotal() * Decimal('0.18')

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=8, decimal_places=2)  # Price at time of order
    special_instructions = models.TextField(blank=True)

    class Meta:
        unique_together = ['order', 'menu_item']

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

    def get_total_price(self):
        return self.quantity * self.price

class Cart(models.Model):
    """Shopping cart for users"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user.username}"

    def get_total_price(self):
        return sum(item.get_total_price() for item in self.items.all())

    def get_total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    def get_subtotal(self):
        return sum(item.get_total_price() for item in self.items.all())
    
    def get_gst_amount(self):
        return self.get_subtotal() * Decimal('0.18')
    
    def get_total_with_tax(self):
        return self.get_subtotal() + self.get_gst_amount()
    
    def is_empty(self):
        return not self.items.exists()

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    special_instructions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['cart', 'menu_item']

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name}"

    def get_total_price(self):
        return self.quantity * self.menu_item.price

    @property
    def item_total(self):
        """Calculate total price for this cart item"""
        return self.get_total_price()
