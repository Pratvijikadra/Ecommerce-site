from django.urls import path

from accounts.views import login_page, register_page, activate_email, cart, add_to_cart,remove_cart, update_cart_quantity, remove_coupon, success, logout_user



urlpatterns = [
    path('login/', login_page, name='login'),
    path('register/', register_page, name='register'),
    path('activate/<email_token>/', activate_email, name='activate'),
    path('cart/', cart, name='cart'),
    path('add-to-cart/<uuid:uid>/', add_to_cart, name='add_to_cart'),
    path('remove-cart/<uuid:cart_item_uid>/', remove_cart, name='remove_cart'),
    path('update-cart-quantity/', update_cart_quantity, name='update_cart_quantity'),
    path('remove-coupon/<cart_id>/', remove_coupon, name='remove_coupon'),
    path('success/',success, name='success'),
    path('logout/', logout_user, name='logout_user'),
    



]
