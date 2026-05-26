from django.db import transaction
from .models import Order, UserStats

# The Service Layer pattern consolidates all domain business logic into explicit services.
# This prevents thin controllers (views) and fat models, providing a clear boundary for operations.
def create_order(user, total):
    """
    Creates an Order and updates the corresponding UserStats explicitly in a single transaction.
    This replaces the implicit post_save signal.
    """
    # transaction.atomic() wraps the block in a database transaction.
    # If any error occurs during order creation or stats calculation,
    # all database operations are rolled back, preventing orphaned or corrupt records.
    with transaction.atomic():
        # Step 1: Instantiates and saves the new Order object.
        # Note: Since the signal's automatic registration is disabled, this does not trigger side-effects.
        order = Order.objects.create(user=user, total=total, status='PENDING')
        
        # Step 2: Retrieves the stats record for this user or instantiates a new one if it is their first purchase.
        user_stats, _ = UserStats.objects.get_or_create(user=user)
        
        # Step 3: Increment the total count of completed orders.
        user_stats.order_count += 1
        
        # Step 4: Increase the total spent using safe Decimal calculations to ensure math precision.
        user_stats.total_spent += total
        
        # Step 5: Persists the updated aggregation fields to the database.
        user_stats.save()
        
        # Return the created order to the caller.
        return order
