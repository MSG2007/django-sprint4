from django.urls import path

from . import views

app_name = 'blog'
urlpatterns = [
    path('', views.HomePage.as_view(), name='index'),
    path('profile/<str:username>/', views.ProfilePage.as_view(),
         name='profile'),
    path('edit_profile/', views.ProfileSettings.as_view(),
         name='edit_profile'),
    path('category/<slug:category_slug>/', views.CategoryPage.as_view(),
         name='category_posts'),
    path('posts/create/', views.NewPost.as_view(), name='create_post'),
    path('posts/<int:post_id>/', views.PostPage.as_view(), name='post_detail'),
    path('posts/<int:post_id>/edit/', views.PostEditor.as_view(),
         name='edit_post'),
    path('posts/<int:post_id>/delete/', views.PostRemoval.as_view(),
         name='delete_post'),
    path('posts/<int:post_id>/comment/', views.NewComment.as_view(),
         name='add_comment'),
    path('posts/<int:post_id>/edit_comment/<int:comment_id>/',
         views.CommentEditor.as_view(), name='edit_comment'),
    path('posts/<int:post_id>/delete_comment/<int:comment_id>/',
         views.CommentRemoval.as_view(), name='delete_comment'),
]
