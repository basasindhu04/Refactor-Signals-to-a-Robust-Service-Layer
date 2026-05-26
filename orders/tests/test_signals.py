from django.test import TestCase
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from orders.models import Order, UserStats
from orders.signals import update_user_stats_on_order_save
from decimal import Decimal

class OrderSignalTests(TestCase):
    def setUp(self):
        # Explicitly connect signal for this test case to ensure test control and predictability
        post_save.connect(update_user_stats_on_order_save, sender=Order)
        self.user = User.objects.create_user(username='testuser', password='password')

    def tearDown(self):
        # Explicitly disconnect signal for isolation to prevent leakage into other test files
        post_save.disconnect(update_user_stats_on_order_save, sender=Order)

    def test_order_creation_triggers_signal(self):
        # Ensure stats don't exist yet
        self.assertFalse(UserStats.objects.filter(user=self.user).exists())

        # Create order
        Order.objects.create(user=self.user, total=Decimal('100.50'), status='PENDING')

        # UserStats should be created and updated
        stats = UserStats.objects.get(user=self.user)
        self.assertEqual(stats.order_count, 1)
        self.assertEqual(stats.total_spent, Decimal('100.50'))

        # Create another order
        Order.objects.create(user=self.user, total=Decimal('50.25'), status='PENDING')
        stats.refresh_from_db()
        self.assertEqual(stats.order_count, 2)
        self.assertEqual(stats.total_spent, Decimal('150.75'))

    def test_bulk_update_bypasses_signal(self):
        # Create an order
        order = Order.objects.create(user=self.user, total=Decimal('100.00'), status='PENDING')
        stats = UserStats.objects.get(user=self.user)
        self.assertEqual(stats.order_count, 1)
        self.assertEqual(stats.total_spent, Decimal('100.00'))

        # Do a bulk update on the order
        Order.objects.filter(id=order.id).update(total=Decimal('200.00'))

        # Check order total is updated in database
        order.refresh_from_db()
        self.assertEqual(order.total, Decimal('200.00'))

        # Prove that UserStats was NOT updated (bulk update bypasses signals)
        stats.refresh_from_db()
        self.assertEqual(stats.total_spent, Decimal('100.00'))  # Should still be old value!
