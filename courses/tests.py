from django.test import TestCase
from django.urls import reverse


class ContactsPageTests(TestCase):
    def test_contacts_page_is_available(self):
        response = self.client.get(reverse('contacts'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ООО «РесурсПлюс»')
