from django.test import TestCase
from .models import AboutUs, TermsAndConditions, PrivacyPolicy


class AboutUsTestCase(TestCase):
    def setUp(self):
        AboutUs.objects.create(
            title="About Us",
            content="This is the about us page."
        )
    
    def test_about_us_creation(self):
        about_us = AboutUs.objects.get(title="About Us")
        self.assertEqual(about_us.content, "This is the about us page.")


class TermsAndConditionsTestCase(TestCase):
    def setUp(self):
        TermsAndConditions.objects.create(
            title="Terms and Conditions",
            content="These are the terms and conditions."
        )
    
    def test_terms_creation(self):
        terms = TermsAndConditions.objects.get(title="Terms and Conditions")
        self.assertEqual(terms.content, "These are the terms and conditions.")


class PrivacyPolicyTestCase(TestCase):
    def setUp(self):
        PrivacyPolicy.objects.create(
            title="Privacy Policy",
            content="This is the privacy policy."
        )
    
    def test_privacy_policy_creation(self):
        policy = PrivacyPolicy.objects.get(title="Privacy Policy")
        self.assertEqual(policy.content, "This is the privacy policy.")
