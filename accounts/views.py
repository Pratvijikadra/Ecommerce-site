

from django.shortcuts import redirect, render
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponseRedirect, HttpResponse
from .models import Profile
from products.models import *
from accounts.models import Cart, CartItems
from django.shortcuts import  get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import razorpay
from django.template.loader import render_to_string
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
import threading


# Create your views here.



def login_page(request):

    if request.method == 'POST':
       
        email = request.POST.get('email')
        password = request.POST.get('password')

        user_obj = User.objects.filter(username=email)

        if not user_obj.exists():
            messages.warning(request, 'Account does not exist.')
            return HttpResponseRedirect(request.path_info)
        

        if not user_obj[0].profile.is_email_verified:
            messages.warning(request, 'Your account is not varified yet. Please check your email.')
            return HttpResponseRedirect(request.path_info)
        
        user_obj = authenticate(username=email, password=password)
        if user_obj:
            login(request, user_obj)
            return HttpResponseRedirect('/')

        messages.error(request, 'Invalid username or password.')
        return HttpResponseRedirect(request.path_info)


    return render(request, 'accounts/login.html')


def register_page(request):

    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')

        user_obj = User.objects.filter(username=email)



        if user_obj.exists():
            messages.warning(request, 'Email already exists.')
            return HttpResponseRedirect(request.path_info)
        
        print(email)
        
        user_obj = User.objects.create(first_name=first_name, last_name=last_name, email=email, username=email)
        user_obj.set_password(password)
        user_obj.save()

        messages.success(request, 'An email has been sent to your email.')
        return HttpResponseRedirect(request.path_info)

    return render(request, 'accounts/register.html')



def activate_email(request, email_token):
    try:

        user = Profile.objects.get(email_token=email_token)
        user.is_email_verified = True
        user.save()

        return redirect('/')
    
    except Exception as e:
        return HttpResponse('Invalid Email Token')
    







def add_to_cart(request, uid):
    variant = request.GET.get('variant')
    color = request.GET.get('color')
    quantity_str = request.GET.get('quantity', '1')
    
    try:
        quantity = int(quantity_str)
    except ValueError:
        quantity = 1

    product = get_object_or_404(Product, uid=uid)
    user = request.user

    if not user.is_authenticated:
        # messages.warning(request, "Please login to add products to cart.")
        return redirect('login')

    cart, _ = Cart.objects.get_or_create(user=user, is_paid=False)

    size_variant = None
    if variant and variant != 'None':
        size_variant = SizeVariant.objects.filter(size_name=variant).first()

    color_variant = None
    if color and color != 'None':
        color_variant = ColorVariant.objects.filter(color_name=color.strip()).first()

    cart_item = CartItems.objects.filter(
        cart=cart,
        product=product,
        size_variant=size_variant,
        color_variant=color_variant
    ).first()

    if cart_item:
        cart_item.quantity += quantity
        cart_item.save()
    else:
        CartItems.objects.create(
            cart=cart,
            product=product,
            size_variant=size_variant,
            color_variant=color_variant,
            quantity=quantity
        )

    messages.success(request, f"{product.product_name} added to cart successfully!")
    return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))







def remove_cart(request, cart_item_uid):
    try:
        # 1. Pehle cart item ko dhoondhein aur uske cart object ka reference lein
        cart_item = CartItems.objects.get(uid=cart_item_uid)
        cart_obj = cart_item.cart
        
        # 2. Item ko delete karein
        cart_item.delete()

        # 3. Item delete hone ke baad naya subtotal nikalein
        cart_subtotal = cart_obj.get_cart_subtotal()

        # 4. CHECK: Agar coupon laga hua hai aur naya total minimum amount se kam ho gaya hai
        if cart_obj.coupon and cart_subtotal < cart_obj.coupon.minimum_amount:
            min_amt = cart_obj.coupon.minimum_amount
            
            # English Dynamic Message for Django Messages
            messages.warning(
                request, 
                f"Coupon removed! Minimum order amount should be ₹{min_amt} to apply this coupon."
            )
            
            # Coupon ko remove karke cart save karein
            cart_obj.coupon = None
            cart_obj.save()
        else:
            # Agar coupon valid hai ya koi coupon nahi tha, toh normal success message
            messages.success(request, "Item removed from cart successfully.")

    except Exception as e:
        print(e)
        messages.error(request, "Something went wrong while removing the item.")

    return HttpResponseRedirect(request.META.get('HTTP_REFERER'))



from django.conf import settings





def cart(request):
    cart_obj = None
    try:
        cart_obj = Cart.objects.get(is_paid=False, user=request.user)
    except Exception as e:
        print(e)

    if request.method == 'POST':
        coupon = request.POST.get('coupon')
        coupon_obj = Coupon.objects.filter(coupon_code__icontains=coupon)
        
        if not coupon_obj.exists():
            messages.error(request, 'Invalid coupon code.')
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
        
        if cart_obj.coupon:
            messages.warning(request, 'You have already applied a coupon.')
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
        
        # dynamic base total check bina coupon deduction ke
        base_total = sum(item.get_product_price() for item in cart_obj.cart_items.all())
        if base_total < coupon_obj[0].minimum_amount:
            messages.warning(request, f'Minimum Amount should be {coupon_obj[0].minimum_amount} to apply this coupon.')
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
        
        if coupon_obj[0].is_expired:
            messages.warning(request, 'This coupon has expired.')
            return HttpResponseRedirect(request.META.get('HTTP_REFERER'))

        cart_obj.coupon = coupon_obj[0]
        cart_obj.save()

        messages.success(request, 'Coupon applied successfully.')
        return HttpResponseRedirect(request.META.get('HTTP_REFERER'))
    
    # FIX 1: payment ko shuru me None rakhein
    payment = None

    # FIX 2: Check karein ki cart_obj ho aur usme items ho + total 0 se bada ho
    if cart_obj and cart_obj.cart_items.exists() and cart_obj.get_cart_total() > 0:
        client = razorpay.Client(auth=(settings.RAZOR_PAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        
        # Float se safety ke liye int() ka use kiya
        total_amount = int(cart_obj.get_cart_total() * 100)
        
        payment = client.order.create({
            'amount': total_amount, 
            'currency': 'INR', 
            'payment_capture': 1
        })

        cart_obj.razor_pay_order_id = payment['id']
        cart_obj.save()

        print("*******")
        print(payment)
        print("*******")
    else:
        print("Cart ya toh khali hai ya total 0 hai. Razorpay order nahi banaya.")

    # Context me ab sahi payment object (ya None) jayega, bina overwrite huye
    context = {
        'cart': cart_obj, 
        'payment': payment,
        'razorpay_merchant_key': settings.RAZOR_PAY_KEY_ID  # Frontend ke liye key bhi bhej di
    }
    return render(request, 'accounts/cart.html', context)



@csrf_exempt
def update_cart_quantity(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            cart_item_uid = data.get('cart_item_uid')
            new_quantity = int(data.get('quantity', 1))

            cart_item = CartItems.objects.get(uid=cart_item_uid)
            cart_item.quantity = new_quantity
            cart_item.save()

            cart_obj = cart_item.cart
            
          

            item_total_price = cart_item.get_product_price() 

            # Model ka function use karein subtotal ke liye
            cart_subtotal = cart_obj.get_cart_subtotal()


            

            # 2. CHECK: Agar coupon laga hua hai aur naya subtotal minimum amount se kam ho gaya hai
            if cart_obj.coupon and cart_subtotal < cart_obj.coupon.minimum_amount:
                min_amt = cart_obj.coupon.minimum_amount
                messages.warning(request, f'Coupon removed! Minimum Amount should be ₹{min_amt} to apply this coupon.')
                cart_obj.coupon = None # Coupon ko remove kar diya
                cart_obj.save()
                

            # Agar coupon applied hai aur subtotal minimum amount ko meet karta hai tabhi discount dein
            discount = 0
            if cart_obj.coupon and cart_subtotal >= cart_obj.coupon.minimum_amount:
                discount = cart_obj.coupon.discount_price

            grand_total = cart_subtotal - discount
            if grand_total < 0:
                grand_total = 0

            return JsonResponse({
                'success': True,
                'item_total_price': f"₹{item_total_price}",
                'cart_subtotal': f"₹{cart_subtotal}",
                'discount': f"-₹{discount}",
                'grand_total': f"₹{grand_total}"
            })

        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Invalid request'})



def remove_coupon(request, cart_id):
    # Try-except ki jagah get_object_or_404 use karna safe hota hai
    cart = get_object_or_404(Cart, uid=cart_id)
    
    if cart.coupon:
        cart.coupon = None
        cart.save()
        messages.success(request, 'Coupon has been removed successfully.')
    else:
        messages.info(request, 'No coupon was applied.')
        
    return HttpResponseRedirect(request.META.get('HTTP_REFERER'))


def send_invoice_email(cart_obj):
    try:
        subject = f'🎁 Order Confirmed! Invoice for Order ID: {cart_obj.razor_pay_order_id}'
        recipient_list = [cart_obj.user.email] # User ka email address
        
        # 1. HTML Template ko string me convert karein aur dynamic data bhein
        context = {'order': cart_obj}
        html_content = render_to_string('emails/invoice.html', context)
        
        # 2. Plain text version banayein (agar kisi ka email HTML support na kare)
        text_content = strip_tags(html_content)
        
        # 3. Email tyyar karein
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.EMAIL_HOST_USER,
            to=recipient_list
        )
        
        # HTML content ko email me attach karein
        email.attach_alternative(html_content, "text/html")
        
        # 4. Email Send karein
        email.send()
        print("Invoice email sent successfully!")
        
    except Exception as e:
        print("Email sending failed:", e)



def success(request):
    order_id = request.GET.get('razorpay_order_id')
    cart = Cart.objects.get(razor_pay_order_id = order_id)
    cart.is_paid = True
    cart.save()
    email_thread = threading.Thread(target=send_invoice_email, args=(cart,))
    email_thread.start()

    if 'cart_id' in request.session:
        del request.session['cart_id']
    return render(request, 'accounts/success.html')








def logout_user(request):
    logout(request) # Yeh user ka session poori tarah clear kar dega
    # messages.success(request, "You have been logged out successfully.")
    return redirect('/') 