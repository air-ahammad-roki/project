from django.urls import path
from . import views

urlpatterns = [
    # API URLs
    path('api/register/', views.register, name='register'),
    path('api/blogs/', views.blog_list_create, name='blog_list_create'),
    path('api/blogs/<int:pk>/', views.blog_detail, name='api_blog_detail'),
    path('api/blogs/<int:pk>/like/', views.blog_like, name='blog_like'),
    path('api/blogs/<int:pk>/comments/', views.blog_comment, name='blog_comment'),
    path('api/categories/', views.category_list, name='category_list'),
    path('api/login/', views.login, name='login'),

    # HTML Template URLs
    path('blogs/', views.blog_list, name='blog_list'),
    path('blog/create/', views.blog_create_page, name='blog_create'),

    path('blog/<int:pk>/',
         views.blog_list_id,
         name='blog_page_detail'),

    path('blog/update/<int:pk>/',
         views.blog_update_page,
         name='blog_update'),

    path('blog/delete/<int:pk>/',
         views.blog_delete_page,
         name='blog_delete'),
]