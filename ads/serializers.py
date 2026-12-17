from rest_framework import serializers
from .models import Ads


class AdsSerializer(serializers.ModelSerializer):
    company_logo_url = serializers.SerializerMethodField()

    def get_company_logo_url(self, obj):
        if obj.company_logo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.company_logo.url)
            return obj.company_logo.url
        return None

    class Meta:
        model = Ads
        fields = [
            'id', 'title', 'description', 'file', 'link_url',
            'company_name', 'company_website', 'company_email', 'company_logo', 'company_logo_url',
            'ads_type', 'is_active', 'response_count', 'start_date', 'end_date', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'response_count']
