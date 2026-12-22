from django.test import TestCase
from rest_framework.test import APIClient


class DocsTest(TestCase):
    def test_docs_available(self):
        r = APIClient().get("/api/docs/")
        self.assertEqual(r.status_code, 200)

# CI/CD update demo
