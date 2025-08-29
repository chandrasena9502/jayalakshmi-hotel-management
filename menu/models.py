from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from PIL import Image

class MenuCategory(models.Model):
    """Menu categories like Tiffins, Biryanis, Rice Items, Meals"""
    CATEGORY_CHOICES = [
        ('tiffins', 'Tiffins'),
        ('biryanis', 'Biryanis'),
        ('rice_items', 'Rice Items'),
        ('meals', 'Meals'),
        ('beverages', 'Beverages'),
        ('desserts', 'Desserts'),
        ('starters', 'Starters'),
        ('chinese', 'Chinese'),
        ('south_indian', 'South Indian'),
    ]
    
    name = models.CharField(max_length=50, choices=CATEGORY_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)  # FontAwesome icons
    order = models.IntegerField(default=0)  # For ordering categories
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'display_name']
        verbose_name_plural = "Menu Categories"
    
    def __str__(self):
        return self.display_name

class MenuItem(models.Model):
    """Individual menu items"""
    VEG_CHOICES = [
        ('veg', 'Vegetarian'),
        ('non_veg', 'Non-Vegetarian'),
        ('vegan', 'Vegan'),
        ('jain', 'Jain Food'),
    ]
    
    SPICE_LEVEL = [
        ('mild', 'Mild'),
        ('medium', 'Medium'),
        ('spicy', 'Spicy'),
        ('extra_spicy', 'Extra Spicy'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=8, decimal_places=2)
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE, related_name='items')
    image = models.ImageField(upload_to='menu_items/', blank=True, null=True)
    
    # Food specifications
    veg_type = models.CharField(max_length=20, choices=VEG_CHOICES, default='veg')
    spice_level = models.CharField(max_length=20, choices=SPICE_LEVEL, default='mild')
    
    # Nutritional info
    calories = models.IntegerField(blank=True, null=True)
    ingredients = models.TextField(blank=True)
    allergens = models.TextField(blank=True)
    
    # Availability
    is_available = models.BooleanField(default=True)
    preparation_time = models.IntegerField(default=15)  # in minutes
    
    # Admin fields
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # SEO and display
    slug = models.SlugField(unique=True, blank=True)
    is_special = models.BooleanField(default=False)  # Today's special
    is_popular = models.BooleanField(default=False)  # Popular items
    
    class Meta:
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['category', 'is_available']),
            models.Index(fields=['is_special', 'is_popular']),
        ]
    
    def __str__(self):
        return f"{self.name} - ₹{self.price}"
    
    def get_absolute_url(self):
        return reverse('menu:item_detail', kwargs={'slug': self.slug})
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
        
        # Optimize image size
        if self.image:
            img = Image.open(self.image.path)
            if img.height > 400 or img.width > 400:
                output_size = (400, 400)
                img.thumbnail(output_size)
                img.save(self.image.path)