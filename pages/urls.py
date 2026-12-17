from django.urls import path
from .views import AboutUsView, TermsAndConditionsView, PrivacyPolicyView

urlpatterns = [
    path('about-us/', AboutUsView.as_view(), name='about-us'),
    path('terms-conditions/', TermsAndConditionsView.as_view(), name='terms-conditions'),
    path('privacy-policy/', PrivacyPolicyView.as_view(), name='privacy-policy'),
]
