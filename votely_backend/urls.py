from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import RedirectView
from drf_yasg import openapi
from rest_framework import permissions, settings
from drf_yasg.views import get_schema_view
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from votely_backend.admin import admin_site

schema_view = get_schema_view(
   openapi.Info(
      title="Votely Backend API",
      default_version='v1',
      description="Votely Backend API Documentation",
      terms_of_service="",
      contact=openapi.Contact(email="siam.dev404@gmail.com", name="Md Masipul Islam Siam", role="Backend Developer"),
      license=openapi.License(name="MIT License"),
   ),
   public=True,
   permission_classes=(permissions.AllowAny,),
)


urlpatterns = [
    path('admin/', admin_site.urls),
   path('jazmin-admin/', RedirectView.as_view(url='/admin/polls/poll/', permanent=False)),
    # Redirect old jazmin-admin URL (cached 301 in browsers) → /admin/
    re_path(r'^jazmin-admin/(?P<rest>.*)$', RedirectView.as_view(url='/admin/%(rest)s', permanent=False)),
    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/chats/', include('chats.urls')),
    path('api/v1/polls/', include('polls.urls')),
    path('api/v1/billing/', include('billing.urls')),
    path('api/v1/social/', include('social.urls')),
    path('api/v1/pages/', include('pages.urls')),
    path('api/v1/ads/', include('ads.urls')),

    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    
    # API schema (JSON)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),

    # ReDoc UI
    path('redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]


if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)