from django.shortcuts import render
from products.models import Product, ProductImage
from accounts.models import CartItems, ColorVariant, SizeVariant
from django.http import JsonResponse
from django.db.models import Q




# Create your views here.


from django.http import HttpResponse





def get_product(request, slug):
    try:
        product = Product.objects.get(slug=slug)
        context = {'product': product}

        selected_size = request.GET.get('size')
        selected_color = request.GET.get('color')

        if not selected_color:
            first_image = product.product_images.first()
            if first_image and first_image.color_variant:
                selected_color = first_image.color_variant.color_name

        # --- CART CHECK LOGIC ---
        is_in_cart = False
        if request.user.is_authenticated:
            size_obj = None
            if selected_size and selected_size != 'None':
                size_obj = SizeVariant.objects.filter(size_name=selected_size).first()

            color_obj = None
            if selected_color and selected_color != 'None':
                color_obj = ColorVariant.objects.filter(color_name=selected_color.strip()).first()

            is_in_cart = CartItems.objects.filter(
                cart__user=request.user,
                cart__is_paid=False,
                product=product,
                size_variant=size_obj,
                color_variant=color_obj
            ).exists()
        
        context['is_in_cart'] = is_in_cart

        # --- PRICE & IMAGES UPDATE LOGIC ---
        current_price = product.price

        if selected_size:
            # size variant implementation ke hisab se price derive karein
            price_by_size = product.get_product_price_by_size(selected_size)
            context['selected_size'] = selected_size
            current_price = price_by_size

        if selected_color:
            color_variant = product.color_variants.filter(color_name=selected_color).first()
            if color_variant:
                context['selected_color'] = selected_color
                if not selected_size: # Agar size se pehle hi price change nahi hua hai
                    current_price = product.price + color_variant.price
                
                selected_color_images = ProductImage.objects.filter(product=product, color_variant=color_variant)
                context['product_images'] = selected_color_images
                if selected_color_images.exists():
                    context['selected_big_image'] = selected_color_images.first()

        if not request.GET.get('color'):
            context['selected_color'] = selected_color

        context['updated_price'] = current_price

        # BIG IMAGE BY SELECTION
        selected_image_id = request.GET.get('image')
        if selected_image_id:
            selected_big_image = ProductImage.objects.filter(uid=selected_image_id).first()
            if selected_big_image:
                context['selected_big_image'] = selected_big_image
                context['selected_image'] = selected_image_id

        return render(request, 'product/product.html', context=context)

    except Exception as e:
        return HttpResponse(f"ERROR: {e}")
    








def search_products_api(request):
    query = request.GET.get('q', '').strip()
    results = []
    
    if query:
        # Product name ya description me keyword filter karna
        products = Product.objects.filter(
            Q(product_name__icontains=query) | Q(product_description__icontains=query)
        )[:6] # Top 6 results hi dikhayenge flipkart ki tarah
        
        for p in products:
            # Safe Image handle karne ke liye
            image_url = '/media/defaults/no-image.png'
            if p.product_images.exists():
                image_url = p.product_images.first().image.url

            results.append({
                'name': p.product_name,
                'slug': p.slug, # Product redirection ke liye
                'price': p.price,
                'category': p.category.category_name if p.category else "",
                'image': image_url
            })
            
    return JsonResponse({'results': results})


# 2. Yeh view normal Full Search Result page load karega jab user Form Submit karega
def search_products_page(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.none()
    
    if query:
        products = Product.objects.filter(
            Q(product_name__icontains=query) | Q(product_description__icontains=query)
        )
        
    context = {'products': products, 'query': query}
    return render(request, 'product/search_results.html', context) # Apne product list page ka link dein






