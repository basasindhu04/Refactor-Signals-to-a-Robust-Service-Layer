from django.db.models.signals import post_save
from django.db.models import F
from django.dispatch import receiver
from .models import Order, UserStats

# Legacy signal handler designed to keep UserStats synchronized.
# Note: The @receiver decorator is explicitly removed to prevent automatic global binding during import,
# which ensures clean isolation for test suites and service execution.
def update_user_stats_on_order_save(sender, instance, created, **kwargs):
    # Only perform the update when a new Order record is created.
    if created:
        # Pre-instantiate the UserStats record to guarantee it exists before performing an F-expression update.
        UserStats.objects.get_or_create(user=instance.user)
        
        # We perform an F-expression update directly at the SQL level to prevent concurrency race conditions.
        # This keeps the math accurate even when multiple threads attempt to update the same user's stats simultaneously.
        UserStats.objects.filter(user=instance.user).update(
            order_count=F('order_count') + 1,
            total_spent=F('total_spent') + instance.total,
        )
