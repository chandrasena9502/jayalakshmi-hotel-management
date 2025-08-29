from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction
from datetime import timedelta
from decimal import Decimal
import json
import logging

from .models import Order, OrderItem, Cart, CartItem
from .forms import OrderForm

logger = logging.getLogger(__name__)

def calculate_gst(subtotal):
    """Calculate GST amount (18%)"""
    return subtotal * Decimal('0.18')

@login_required
def checkout(request):
    """Secure checkout process with proper validation"""
    try:
        cart = Cart.objects.get(user=request.user)
        if cart.is_empty():
            messages.error(request, 'Your cart is empty')
            return redirect('menu:view_cart')
    except Cart.DoesNotExist:
        messages.error(request, 'Your cart is empty')
        return redirect('menu:view_cart')

    cart_items = cart.items.select_related('menu_item').all()
    
    # Calculate totals using cart methods
    cart_subtotal = cart.get_subtotal()
    gst_amount = cart.get_gst_amount()
    cart_total = cart.get_total_with_tax()

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Create order
                    order = form.save(commit=False)
                    order.customer = request.user
                    order.total_amount = cart_total
                    order.save()

                    # Create order items
                    order_items = []
                    total_prep_time = 0
                    
                    for cart_item in cart_items:
                        # Verify item is still available
                        if not cart_item.menu_item.is_available:
                            raise ValidationError(f"{cart_item.menu_item.name} is no longer available")
                        
                        order_item = OrderItem(
                            order=order,
                            menu_item=cart_item.menu_item,
                            quantity=cart_item.quantity,
                            price=cart_item.menu_item.price,
                            special_instructions=cart_item.special_instructions
                        )
                        order_items.append(order_item)
                        total_prep_time += cart_item.menu_item.preparation_time * cart_item.quantity

                    # Bulk create order items
                    OrderItem.objects.bulk_create(order_items)

                    # Set estimated delivery time
                    order.estimated_delivery = timezone.now() + timedelta(minutes=total_prep_time)
                    order.save()

                    # Clear cart after successful order creation
                    cart.items.all().delete()

                    messages.success(request, f'Order placed successfully! Order ID: {order.order_id}')
                    return redirect('orders:payment', order_id=order.order_id)

            except ValidationError as e:
                messages.error(request, str(e))
            except Exception as e:
                logger.error(f"Checkout error for user {request.user.id}: {str(e)}")
                messages.error(request, 'An error occurred while processing your order. Please try again.')
    else:
        form = OrderForm()

    context = {
        'cart': cart,
        'cart_items': cart_items,
        'cart_subtotal': cart_subtotal,
        'gst_amount': gst_amount,
        'cart_total': cart_total,
        'form': form,
    }
    return render(request, 'orders/checkout.html', context)

@login_required
def payment(request, order_id):
    """Enhanced payment processing with better security"""
    order = get_object_or_404(Order, order_id=order_id, customer=request.user)
    
    # Prevent payment for already paid orders
    if order.payment_status == 'completed':
        return redirect('orders:payment_success', order_id=order.order_id)
    
    order_items = order.items.select_related('menu_item').all()
    
    # Calculate amounts
    cart_subtotal = order.get_subtotal()
    gst_amount = order.get_gst_amount()
    cart_total = order.total_amount

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        
        if payment_method in dict(Order.PAYMENT_METHODS).keys():
            try:
                with transaction.atomic():
                    # Update order status
                    order.payment_method = payment_method
                    order.payment_status = 'completed'
                    order.status = 'confirmed'
                    order.transaction_id = f"TXN_{order.order_id}_{timezone.now().strftime('%Y%m%d%H%M%S')}"
                    order.save()

                    # Log successful payment
                    logger.info(f"Payment completed - Order: {order.order_id}, Method: {payment_method}, Amount: ₹{cart_total}")

                messages.success(request, 'Payment completed successfully!')
                return redirect('orders:payment_success', order_id=order.order_id)
                
            except Exception as e:
                logger.error(f"Payment processing error for order {order.order_id}: {str(e)}")
                messages.error(request, 'Payment processing failed. Please try again.')
        else:
            messages.error(request, 'Please select a valid payment method')

    context = {
        'order': order,
        'order_items': order_items,
        'cart_items': order_items,  # For template compatibility
        'cart_subtotal': cart_subtotal,
        'gst_amount': gst_amount,
        'cart_total': cart_total,
        'payment_methods': Order.PAYMENT_METHODS,
    }
    return render(request, 'orders/payment.html', context)

@login_required
def payment_success(request, order_id):
    """Payment success confirmation page"""
    order = get_object_or_404(Order, order_id=order_id, customer=request.user)
    order_items = order.items.select_related('menu_item').all()
    
    context = {
        'order': order,
        'order_items': order_items,
        'payment_method': order.get_payment_method_display(),
        'cart_subtotal': order.get_subtotal(),
        'gst_amount': order.get_gst_amount(),
        'cart_total': order.total_amount,
    }
    return render(request, 'orders/payment_success.html', context)

@login_required
def order_success(request, order_id):
    """Order success confirmation page"""
    order = get_object_or_404(Order, order_id=order_id, customer=request.user)
    return render(request, 'orders/order_success.html', {'order': order})

@login_required
def order_history(request):
    """User's complete order history with pagination"""
    from django.core.paginator import Paginator
    
    orders = Order.objects.filter(customer=request.user).prefetch_related('items__menu_item').order_by('-created_at')
    
    paginator = Paginator(orders, 10)  # Show 10 orders per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'orders': page_obj,  # For template compatibility
    }
    return render(request, 'orders/order_history.html', context)

@login_required
def order_detail(request, order_id):
    """Detailed view of a specific order"""
    order = get_object_or_404(Order, order_id=order_id, customer=request.user)
    order_items = order.items.select_related('menu_item').all()
    
    context = {
        'order': order,
        'order_items': order_items,
        'cart_subtotal': order.get_subtotal(),
        'gst_amount': order.get_gst_amount(),
        'cart_total': order.total_amount,
    }
    return render(request, 'orders/order_detail.html', context)

@login_required
@csrf_exempt
def cancel_order(request, order_id):
    """Cancel an order (only if not yet confirmed)"""
    if request.method == 'POST':
        order = get_object_or_404(Order, order_id=order_id, customer=request.user)
        
        if order.status in ['pending', 'confirmed']:
            order.status = 'cancelled'
            order.save()
            
            messages.success(request, f'Order #{order.order_id} has been cancelled successfully.')
            return JsonResponse({'success': True, 'message': 'Order cancelled successfully'})
        else:
            return JsonResponse({'success': False, 'message': 'This order cannot be cancelled'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request'})
