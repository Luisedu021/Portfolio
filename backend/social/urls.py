from django.urls import path

from . import views

urlpatterns = [
    path('posts/', views.posts, name='social-posts'),
    path('publish/', views.publish, name='social-publish'),
]
