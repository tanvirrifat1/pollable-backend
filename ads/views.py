from django.utils import timezone
from django.db.models import F
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework import status
from votely_backend.api.response import ApiResponse
from .models import Ads
from .serializers import AdsSerializer


class AdsListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        """Return all currently active ads."""
        now = timezone.now().date()
        ads = Ads.objects.filter(
            is_active=True
        ).filter(
            # Include ads with no date restriction OR within range
            start_date__isnull=True,
            end_date__isnull=True
        ) | Ads.objects.filter(
            is_active=True,
            start_date__lte=now,
            end_date__gte=now
        )
        ads_type = request.query_params.get('type')
        if ads_type:
            ads = ads.filter(ads_type=ads_type)
        serializer = AdsSerializer(ads, many=True, context={'request': request})
        return ApiResponse.success(
            data=serializer.data,
            message='Ads retrieved successfully.',
            status_code=status.HTTP_200_OK
        )


class AdsResponseView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, ad_id):
        """Record a click/response on an ad (increments response_count)."""
        try:
            ad = Ads.objects.get(pk=ad_id, is_active=True)
        except Ads.DoesNotExist:
            return ApiResponse.error(
                message='Ad not found or inactive.',
                status_code=status.HTTP_404_NOT_FOUND
            )
        # Atomic increment to avoid race conditions
        Ads.objects.filter(pk=ad_id).update(response_count=F('response_count') + 1)
        ad.refresh_from_db(fields=['response_count'])
        return ApiResponse.success(
            data={'ad_id': ad.id, 'response_count': ad.response_count},
            message='Response recorded.',
            status_code=status.HTTP_200_OK
        )
