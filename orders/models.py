from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal

# The Order model represents a customer purchase transaction.
# It holds the transactional details including the related customer (User),
# the transaction total, and the current fulfillment status.
class Order(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    # ForeignKey establishes a one-to-many relationship with the Django User model.
    # On user deletion, CASCADE ensures all related orders are deleted to maintain referential integrity.
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    
    # DecimalField is critical for monetary transactions to prevent floating-point precision loss.
    # max_digits=10 allowing values up to 99,999,999.99 with exactly 2 decimal places.
    total = models.DecimalField(max_digits=10, decimal_places=2)
    
    # CharField storing the order's operational state with pre-configured choice constraints.
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Auto-populated timestamp representing when the purchase order record was instantiated.
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Auto-updating timestamp keeping track of the last time any attribute on this order was updated.
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Order {self.id} by {self.user.username} - {self.total}"


# The UserStats model serves as a read-side optimization cache.
# Instead of performing heavy SQL aggregation (SUM/COUNT) over the entire Order table
# for active users, we maintain a pre-aggregated record for instant lookups.
class UserStats(models.Model):
    # OneToOneField ensures that a unique User stats record exists per user account.
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='stats')
    
    # Stores the total sum of money spent by the user, initialized to Decimal('0.00').
    # Decimal type ensures exact calculations during increment updates.
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Keeps a rolling total count of all orders submitted by the user.
    order_count = models.IntegerField(default=0)

    def __str__(self):
        return f"Stats for {self.user.username}: {self.order_count} orders, {self.total_spent} spent"
