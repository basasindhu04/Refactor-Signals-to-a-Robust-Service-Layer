from django.apps import AppConfig

# Configures the application setup metadata for the 'orders' Django app.
class OrdersConfig(AppConfig):
    # Specifies the default auto-increment primary key field type.
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'orders'

    # The ready() method acts as a startup lifecycle hook.
    # It is invoked once when Django finishes loading the application registry.
    def ready(self):
        # We have successfully refactored signals to a robust service layer.
        # Signal registration is disabled to prevent duplicate side effects.
        pass
