from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from blog.views import RegistrationPage

handler404 = 'pages.views.not_found'
handler500 = 'pages.views.internal_error'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/registration/', RegistrationPage.as_view(),
         name='registration'),
    path('auth/', include('django.contrib.auth.urls')),
    path('pages/', include('pages.urls')),
    path('', include('blog.urls')),
]
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT,
    )
