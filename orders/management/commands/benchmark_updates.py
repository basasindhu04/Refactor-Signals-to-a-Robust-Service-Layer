import time
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Sum, Count, F
from orders.models import Order, UserStats

class Command(BaseCommand):
    help = 'Benchmarks individual saves (simulating N+1 signals) vs bulk operations with F-expressions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=1000,
            help='Number of orders to create for the benchmark (default: 1000)'
        )

    def handle(self, *args, **options):
        count = options['count']
        self.stdout.write(self.style.WARNING(f"Starting benchmark with {count} orders..."))

        # Create benchmark user
        user, _ = User.objects.get_or_create(username='benchmark_user')

        # Clean any existing orders/stats
        Order.objects.filter(user=user).delete()
        UserStats.objects.filter(user=user).delete()

        # Ensure user stats exists and is reset
        UserStats.objects.create(user=user, total_spent=Decimal('0.00'), order_count=0)

        # ----------------------------------------------------
        # Scenario A: Individual Save & Stats Update (Simulating N+1 Signals)
        # ----------------------------------------------------
        self.stdout.write("Running Scenario A (Individual saves/updates)...")
        start_time_a = time.perf_counter()
        
        # We run this in a transaction block to ensure execution completes, 
        # but we do individual saves to trigger N+1 queries.
        with transaction.atomic():
            for i in range(count):
                total = Decimal('10.00')
                # Create Order
                order = Order.objects.create(user=user, total=total, status='PENDING')
                # Individual select and save simulating post_save signal
                stats = UserStats.objects.get(user=user)
                stats.order_count += 1
                stats.total_spent += total
                stats.save()
                
        end_time_a = time.perf_counter()
        time_a = end_time_a - start_time_a
        self.stdout.write(self.style.SUCCESS(f"Scenario A completed in {time_a:.4f} seconds."))

        # Verify stats
        stats_a = UserStats.objects.get(user=user)
        self.stdout.write(f"Stats after A - Count: {stats_a.order_count}, Total Spent: {stats_a.total_spent}")

        # Clean database for Scenario B
        Order.objects.filter(user=user).delete()
        UserStats.objects.filter(user=user).delete()
        UserStats.objects.create(user=user, total_spent=Decimal('0.00'), order_count=0)

        # ----------------------------------------------------
        # Scenario B: Optimized Bulk Create and Single F expression Update
        # ----------------------------------------------------
        self.stdout.write("Running Scenario B (Bulk operations + F-expressions)...")
        start_time_b = time.perf_counter()

        with transaction.atomic():
            # 1. Bulk create all Order objects
            orders_to_create = [
                Order(user=user, total=Decimal('10.00'), status='PENDING')
                for _ in range(count)
            ]
            Order.objects.bulk_create(orders_to_create)

            # 2. Perform aggregate sum/count
            totals = Order.objects.filter(user=user).aggregate(
                spent=Sum('total'),
                cnt=Count('id')
            )
            spent = totals['spent'] or Decimal('0.00')
            cnt = totals['cnt'] or 0

            # 3. Update UserStats in a single query using F expressions
            UserStats.objects.filter(user=user).update(
                total_spent=F('total_spent') + spent,
                order_count=F('order_count') + cnt
            )

        end_time_b = time.perf_counter()
        time_b = end_time_b - start_time_b
        self.stdout.write(self.style.SUCCESS(f"Scenario B completed in {time_b:.4f} seconds."))

        # Verify stats
        stats_b = UserStats.objects.get(user=user)
        self.stdout.write(f"Stats after B - Count: {stats_b.order_count}, Total Spent: {stats_b.total_spent}")

        # Clean up database after benchmark
        Order.objects.filter(user=user).delete()
        UserStats.objects.filter(user=user).delete()

        # Calculate speedup
        speedup = time_a / time_b if time_b > 0 else 0

        # Print results table
        self.stdout.write("\n" + "="*50)
        self.stdout.write("BENCHMARK RESULTS".center(50))
        self.stdout.write("="*50)
        self.stdout.write(f"{'Scenario':<30} | {'Execution Time':<15}")
        self.stdout.write("-"*50)
        self.stdout.write(f"{'Scenario A (Individual/Signal)':<30} | {time_a:.4f}s")
        self.stdout.write(f"{'Scenario B (Bulk & F-expression)':<30} | {time_b:.4f}s")
        self.stdout.write("-"*50)
        self.stdout.write(self.style.SUCCESS(f"{'Speedup Factor':<30} | {speedup:.2f}x faster"))
        self.stdout.write("="*50 + "\n")
