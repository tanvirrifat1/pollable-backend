from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from .models import AboutUs, TermsAndConditions, PrivacyPolicy
from .serializers import AboutUsSerializer, TermsAndConditionsSerializer, PrivacyPolicySerializer
from votely_backend.api.response import ApiResponse


class AboutUsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Get About Us content."""
        try:
            about_us = AboutUs.objects.first()
            if not about_us:
                return ApiResponse.error(
                    message='About Us content not found.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            serializer = AboutUsSerializer(about_us)
            return ApiResponse.success(
                data=serializer.data,
                message='About Us retrieved successfully.',
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            return ApiResponse.error(
                message=f'Error retrieving About Us: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TermsAndConditionsView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Get Terms and Conditions content."""
        try:
            terms = TermsAndConditions.objects.first()
            if not terms:
                return ApiResponse.error(
                    message='Terms and Conditions not found.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            serializer = TermsAndConditionsSerializer(terms)
            return ApiResponse.success(
                data=serializer.data,
                message='Terms and Conditions retrieved successfully.',
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            return ApiResponse.error(
                message=f'Error retrieving Terms and Conditions: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PrivacyPolicyView(APIView):
    permission_classes = [AllowAny]
    
    def get(self, request):
        """Get Privacy Policy content."""
        try:
            privacys = PrivacyPolicy.objects.all()
            if not privacys:
                return ApiResponse.error(
                    message='Privacy Policy not found.',
                    status_code=status.HTTP_404_NOT_FOUND
                )
            serializers = PrivacyPolicySerializer(privacys, many=True)
            return ApiResponse.success(
                data=serializers.data,
                message='Privacy Policy retrieved successfully.',
                status_code=status.HTTP_200_OK
            )
        except Exception as e:
            return ApiResponse.error(
                message=f'Error retrieving Privacy Policy: {str(e)}',
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
