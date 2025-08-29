from django.contrib import admin
from django.utils.html import format_html
from .models import MenuCategory, MenuItem

@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'name', 'is_active', 'order', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['display_name', 'name']
    list_editable = ['is_active', 'order']
    ordering = ['order', 'display_name']

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'price', 'veg_type', 'is_available', 
        'is_special', 'is_popular', 'image_preview', 'created_at'
    ]
    list_filter = [
        'category', 'veg_type', 'is_available', 'is_special', 
        'is_popular', 'spice_level', 'created_at'
    ]
    search_fields = ['name', 'description', 'ingredients']
    list_editable = ['is_available', 'is_special', 'is_popular', 'price']
    readonly_fields = ['slug', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'price', 'category', 'image')
        }),
        ('Food Details', {
            'fields': ('veg_type', 'spice_level', 'preparation_time', 'calories')
        }),
        ('Ingredients & Allergens', {
            'fields': ('ingredients', 'allergens'),
            'classes': ('collapse',)
        }),
        ('Availability & Features', {
            'fields': ('is_available', 'is_special', 'is_popular')
        }),
        ('SEO & Meta', {
            'fields': ('slug',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="50" height="50" style="border-radius: 5px;" />',
                obj.image.url
            )
        return "No Image"
    image_preview.short_description = "Image"
    
    def save_model(self, request, obj, form, change):
        if not change:  # If creating new item
            obj.created_by = request.user
        super().save_model(request, obj, form, change)