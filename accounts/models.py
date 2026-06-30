import uuid
from django.db import models
from django.contrib.auth.models import User
from base.models import BaseModel
from django.db.models.signals import post_save
from django.dispatch import receiver
from base.emails import send_account_activation_email
from products.models import Product, SizeVariant, ColorVariant ,Coupon, ProductImage  


class Profile(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    is_email_verified = models.BooleanField(default=False)
    email_token = models.CharField(max_length=100, null=True, blank=True)
    profile_image = models.ImageField(upload_to="profile")

    def get_cart_count(self):
        # return CartItems.objects.filter(cart__is_paid=self.user).count()
        return CartItems.objects.filter(cart__user=self.user, 
                                        cart__is_paid=False).count()
    


@receiver(post_save, sender=User)
def send_email_token(sender, instance, created, **kwargs):
    # try:
    #     if created:
    #         email_token = str(uuid.uuid4())
    #         Profile.objects.create(user=instance, email_token = email_token)
    #         email = instance.email
    #         send_account_activation_email(email, email_token)


    # except Exception as e:
    #     print(e)
    if created:
        try:
            email_token = str(uuid.uuid4())
            # ✅ Profile pehle create hogi taaki mail fail hone par bhi profile ban jaye
            Profile.objects.create(user=instance, email_token=email_token)
            
            email = instance.email
            if email:
                send_account_activation_email(email, email_token)
        except Exception as e:
            print(f"Error in user creation signal: {e}")



class Cart(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="carts")
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True)
    is_paid = models.BooleanField(default=False)
    razor_pay_order_id = models.CharField(max_length=100, null=True, blank=True)
    razor_pay_payment_id = models.CharField(max_length=100, null=True, blank=True)
    razor_pay_payment_signature = models.CharField(max_length=100, null=True, blank=True)



 

    def get_cart_subtotal(self):
        cart_items = self.cart_items.all()
        subtotal = 0
        for cart_item in cart_items:
            item_unit_price = cart_item.product.price
            if cart_item.color_variant:
                item_unit_price += cart_item.color_variant.price
            if cart_item.size_variant:
                item_unit_price += cart_item.size_variant.price
            
            subtotal += (item_unit_price * cart_item.quantity)
        return subtotal

    def get_cart_total(self):
        subtotal = self.get_cart_subtotal() # Upar wale function ko call kiya
        if self.coupon and subtotal >= self.coupon.minimum_amount:
            subtotal -= self.coupon.discount_price
        return max(0, subtotal)
    
class CartItems(BaseModel):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    color_variant = models.ForeignKey(ColorVariant, on_delete=models.SET_NULL, null=True, blank=True)
    size_variant = models.ForeignKey(SizeVariant, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)


    def get_product_price(self):
        price = [self.product.price]
        if self.color_variant:
            color_variant_price = self.color_variant.price
            price.append(color_variant_price)
        if self.size_variant:
            size_variant_price = self.size_variant.price
            price.append(size_variant_price)
        return sum(price) * self.quantity

    def get_product_image(self):
        image = None
        if self.color_variant:

            image = ProductImage.objects.filter(
            product=self.product,
            color_variant=self.color_variant
        ).first()

        if image:
            return image

        return self.product.product_images.first()