from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('payment/<str:order_id>/', views.payment, name='payment'),
    path('payment-success/<str:order_id>/', views.payment_success, name='payment_success'),
    path('success/<str:order_id>/', views.order_success, name='order_success'),
    path('history/', views.order_history, name='order_history'),
    path('detail/<str:order_id>/', views.order_detail, name='order_detail'),
    path('cancel/<str:order_id>/', views.cancel_order, name='cancel_order'),
]
