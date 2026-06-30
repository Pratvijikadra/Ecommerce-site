from django.db import models
from base.models import BaseModel
from django.utils.text import slugify
from django.contrib.auth.models import User



class Category(BaseModel):
    category_name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, null=True, blank=True)
    category_image = models.ImageField(upload_to="categories")


    def save(self, *args, **kwargs):
        self.slug = slugify(self.category_name)
        super(Category, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.category_name
    
class ColorVariant(BaseModel):
    color_name = models.CharField(max_length=100)
    price = models.IntegerField(default=0)

    def __str__(self) -> str:
        return self.color_name

class SizeVariant(BaseModel):
    size_name = models.CharField(max_length=100)
    price = models.IntegerField(default=0)

    def __str__(self) -> str:
        return self.size_name



class Product(BaseModel):
    product_name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products")
    price = models.IntegerField()
    product_description = models.TextField()
    color_variants = models.ManyToManyField(ColorVariant, blank=True)
    size_variants = models.ManyToManyField(SizeVariant, blank=True)


    def save(self, *args, **kwargs):
        self.slug = slugify(self.product_name)
        super(Product, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.product_name



    def get_product_price_by_size(self, size):
        return self.price + SizeVariant.objects.get(size_name=size).price

class ProductImage(BaseModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="product_images")

    color_variant = models.ForeignKey(
        ColorVariant,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )


    image = models.ImageField(upload_to="products")



class Coupon(BaseModel):
    coupon_code = models.CharField(max_length=50, unique=True)
    is_expired = models.BooleanField(default=False)
    discount_price = models.IntegerField(default=100)
    minimum_amount = models.IntegerField(default=1000)

    def __str__(self) -> str:
        return self.coupon_code
    


