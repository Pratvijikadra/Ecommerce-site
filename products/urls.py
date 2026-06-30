from django.urls import path
from products.views import get_product,search_products_api, search_products_page



urlpatterns = [    
   
    path('api/search/', search_products_api, name='search_products_api'),
    path('search/', search_products_page, name='search_products_page'),
    path('<slug>/', get_product, name='get_product'),
 
]