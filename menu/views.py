from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from .models import MenuCategory, MenuItem
from orders.models import Cart, CartItem
import json
from decimal import Decimal
from django.views.decorators.http import require_http_methods

def home(request):
    """Home page with featured items and categories"""
    categories = MenuCategory.objects.filter(is_active=True)
    special_items = MenuItem.objects.filter(is_special=True, is_available=True)[:6]
    popular_items = MenuItem.objects.filter(is_popular=True, is_available=True)[:6]
    
    context = {
        'categories': categories,
        'special_items': special_items,
        'popular_items': popular_items,
    }
    return render(request, 'menu/home.html', context)

def menu_category(request, category_name):
    """Display items by category"""
    category = get_object_or_404(MenuCategory, name=category_name, is_active=True)
    items = MenuItem.objects.filter(category=category, is_available=True)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        items = items.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Filter by veg type
    veg_filter = request.GET.get('veg_type')
    if veg_filter:
        items = items.filter(veg_type=veg_filter)
    
    # Pagination
    paginator = Paginator(items, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'category': category,
        'page_obj': page_obj,
        'search_query': search_query,
        'veg_filter': veg_filter,
    }
    return render(request, 'menu/category.html', context)

def item_detail(request, slug):
    """Detailed view of a menu item"""
    item = get_object_or_404(MenuItem, slug=slug, is_available=True)
    related_items = MenuItem.objects.filter(
        category=item.category,
        is_available=True
    ).exclude(id=item.id)[:4]
    
    context = {
        'item': item,
        'related_items': related_items,
    }
    return render(request, 'menu/item_detail.html', context)

@login_required
@csrf_exempt
def add_to_cart(request):
    """Add item to cart via AJAX"""
    if request.method == 'POST':
        data = json.loads(request.body)
        item_id = data.get('item_id')
        quantity = int(data.get('quantity', 1))
        special_instructions = data.get('special_instructions', '')

        try:
            menu_item = MenuItem.objects.get(id=item_id, is_available=True)
            cart, created = Cart.objects.get_or_create(user=request.user)
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                menu_item=menu_item,
                defaults={
                    'quantity': quantity,
                    'special_instructions': special_instructions
                }
            )
            
            if not created:
                cart_item.quantity += quantity
                cart_item.save()

            return JsonResponse({
                'success': True,
                'message': f'{menu_item.name} added to cart',
                'cart_total': get_cart_count(request.user)
            })

        except MenuItem.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'Item not found'
            })

    return JsonResponse({'success': False, 'message': 'Invalid request'})

@login_required
def view_cart(request):
    """Display cart items with calculated totals"""
    # ✅ FIXED: Get only current user's cart items
    try:
        cart = Cart.objects.get(user=request.user)
        cart_items = CartItem.objects.filter(cart=cart).select_related('menu_item')
    except Cart.DoesNotExist:
        cart_items = []
    
    # Calculate totals
    cart_subtotal = Decimal('0')
    for item in cart_items:
        cart_subtotal += item.quantity * item.menu_item.price
    
    # Calculate other charges
    gst_amount = calculate_gst(cart_subtotal)
    cart_total = cart_subtotal + gst_amount
    
    context = {
        'cart_items': cart_items,
        'cart_subtotal': cart_subtotal,
        'gst_amount': gst_amount,
        'cart_total': cart_total,
    }
    return render(request, 'menu/cart.html', context)

@login_required
@require_http_methods(["POST"])
def remove_from_cart(request, item_id):
    """Remove item from cart via AJAX"""
    try:
        # ✅ FIXED: Ensure user owns this cart item
        cart = Cart.objects.get(user=request.user)
        cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
        
        # Store cart_id before deletion
        cart_id = cart_item.cart.id
        cart_item.delete()
        
        # Calculate updated totals
        cart_subtotal = calculate_cart_subtotal(cart_id)
        gst_amount = calculate_gst(cart_subtotal)
        cart_total = cart_subtotal + gst_amount

        return JsonResponse({
            'success': True,
            'cart_subtotal': float(cart_subtotal),
            'gst_amount': float(gst_amount),
            'cart_total': float(cart_total),
            'message': 'Item removed from cart successfully'
        })

    except (CartItem.DoesNotExist, Cart.DoesNotExist):
        return JsonResponse({
            'success': False,
            'message': 'Item not found in cart'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error removing item: {str(e)}'
        })

@login_required
@require_http_methods(["POST"])
def update_cart_quantity(request, item_id):
    """Update cart item quantity via AJAX"""
    try:
        # Parse JSON data
        data = json.loads(request.body)
        action = data.get('action')
        
        # ✅ FIXED: Ensure user owns this cart item
        cart = Cart.objects.get(user=request.user)
        cart_item = get_object_or_404(CartItem, id=item_id, cart=cart)
        
        # Update quantity based on action
        if action == 'increment':
            cart_item.quantity += 1
        elif action == 'decrement':
            cart_item.quantity -= 1
        else:
            return JsonResponse({
                'success': False,
                'message': 'Invalid action'
            })
        
        # Remove item if quantity becomes 0
        if cart_item.quantity <= 0:
            cart_item.delete()
            
            # ✅ FIXED: Pass correct cart_id
            cart_subtotal = calculate_cart_subtotal(cart.id)
            gst_amount = calculate_gst(cart_subtotal)
            cart_total = cart_subtotal + gst_amount
            
            return JsonResponse({
                'success': True,
                'new_quantity': 0,
                'item_total': 0,
                'cart_subtotal': float(cart_subtotal),
                'gst_amount': float(gst_amount),
                'cart_total': float(cart_total),
                'message': 'Item removed from cart'
            })
        
        # Save the updated cart item
        cart_item.save()
        
        # Calculate totals
        item_total = cart_item.quantity * cart_item.menu_item.price
        cart_subtotal = calculate_cart_subtotal(cart.id)
        gst_amount = calculate_gst(cart_subtotal)
        cart_total = cart_subtotal + gst_amount
        
        return JsonResponse({
            'success': True,
            'new_quantity': cart_item.quantity,
            'item_total': float(item_total),
            'cart_subtotal': float(cart_subtotal),
            'gst_amount': float(gst_amount),
            'cart_total': float(cart_total),
            'message': 'Cart updated successfully'
        })

    except (CartItem.DoesNotExist, Cart.DoesNotExist):
        return JsonResponse({
            'success': False,
            'message': 'Item not found in cart'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error updating cart: {str(e)}'
        })

def calculate_cart_subtotal(cart_id):
    """Calculate cart subtotal for a specific cart"""
    cart_items = CartItem.objects.filter(cart_id=cart_id).select_related('menu_item')
    subtotal = sum(Decimal(str(item.quantity)) * item.menu_item.price for item in cart_items)
    return subtotal

def calculate_gst(subtotal):
    """Calculate GST (18%)"""
    return subtotal * Decimal('0.18')

def get_cart_count(user):
    """Get total number of items in cart"""
    if user.is_authenticated:
        try:
            cart = Cart.objects.get(user=user)
            # ✅ FIXED: Get count from CartItem through cart relationship
            return CartItem.objects.filter(cart=cart).aggregate(
                total=Sum('quantity')
            )['total'] or 0
        except Cart.DoesNotExist:
            return 0
    return 0

def clear_cart(user):
    """Clear all items from user's cart"""
    try:
        cart = Cart.objects.get(user=user)
        CartItem.objects.filter(cart=cart).delete()
    except Cart.DoesNotExist:
        pass  # No cart to clear

# Context processor for cart count (add this to your context_processors.py)
def cart_context(request):
    """Add cart count to all templates"""
    if request.user.is_authenticated:
        cart_count = get_cart_count(request.user)
        try:
            cart = Cart.objects.get(user=request.user)
            # ✅ FIXED: Pass cart.id instead of user object
            cart_subtotal = calculate_cart_subtotal(cart.id)
        except Cart.DoesNotExist:
            cart_subtotal = Decimal('0')
    else:
        cart_count = 0
        cart_subtotal = Decimal('0')
    
    return {
        'cart_count': cart_count,
        'cart_subtotal': cart_subtotal,
    }
