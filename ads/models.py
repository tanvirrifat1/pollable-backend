from django.db import models



class Ads(models.Model):
    title = models.CharField(max_length=255, help_text="Title of the ad")
    description = models.TextField(null=True, blank=True, help_text="Description of the ad")
    file = models.FileField(upload_to='ads_files/', help_text="File for the ad (image or video)")
    link_url = models.URLField(null=True, blank=True, help_text="Click-through URL for the ad")
    company_name = models.CharField(null=True, blank=True, max_length=255, help_text="Name of the company")
    company_website = models.URLField(null=True, blank=True, help_text="Website of the company")
    company_email = models.EmailField(null=True, blank=True, help_text="Email of the company")
    company_logo = models.ImageField(upload_to='ads_logos/', null=True, blank=True, help_text="Logo of the company")

    start_date = models.DateField(null=True, blank=True, help_text="Start date of the ad")
    end_date = models.DateField(null=True, blank=True, help_text="End date of the ad")
    is_active = models.BooleanField(default=True, help_text="Whether the ad is active")
    ads_type = models.CharField(max_length=50, choices=[('banner', 'Banner'), ('sidebar', 'Sidebar'), ('feed', 'In-Feed'), ('video', 'Video')], default='banner', help_text="Type of the ad")
    response_count = models.PositiveIntegerField(default=0, help_text="Number of times this ad was clicked/responded to")
    created_at = models.DateTimeField(auto_now_add=True, help_text="Creation timestamp of the ad")

    def __str__(self):
        return self.title
  
