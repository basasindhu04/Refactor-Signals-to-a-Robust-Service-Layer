from django.test import TestCase
from django.contrib.auth.models import User
from orders.models import Order, UserStats
from orders.services import create_order
from decimal import Decimal

# Test suite dedicated to validating the behavior of the Order Service Layer.
# We ensure it creates orders and increments statistics accurately in isolation.
class OrderServiceTests(TestCase):
    # Set up test database state. Runs prior to each individual test method.
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')

    # Verifies that create_order service correctly registers an order and computes stats.
    def test_create_order_service_creates_order_and_updates_stats(self):
        # Assert that UserStats table has no record for this user initially.
        self.assertFalse(UserStats.objects.filter(user=self.user).exists())

        # Invoke the service function to submit a purchase order.
        order = create_order(self.user, Decimal('150.00'))

        # Verify that the order attributes align exactly with the input arguments.
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total, Decimal('150.00'))

        # Check that UserStats record was created and populated with precise counts/sums.
        stats = UserStats.objects.get(user=self.user)
        self.assertEqual(stats.order_count, 1)
        self.assertEqual(stats.total_spent, Decimal('150.00'))

        # Place a second order to verify stats increment correctly.
        create_order(self.user, Decimal('50.00'))
        
        # Reload stats values from the database to synchronize local cache.
        stats.refresh_from_db()
        self.assertEqual(stats.order_count, 2)
        self.assertEqual(stats.total_spent, Decimal('200.00'))
