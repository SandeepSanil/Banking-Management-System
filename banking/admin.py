from django.contrib import admin

from .models import Account, Customer, Transaction


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("customer_id", "customer_name", "email", "phone", "created_at")
    search_fields = ("customer_name", "email", "phone")


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = (
        "account_number",
        "customer",
        "account_type",
        "balance",
        "account_status",
    )
    list_filter = ("account_type", "account_status")
    search_fields = ("account_number", "customer__customer_name")
    readonly_fields = ("account_number", "balance")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_id",
        "account",
        "transaction_type",
        "amount",
        "transaction_date",
    )
    list_filter = ("transaction_type", "transaction_date")
    search_fields = ("account__account_number", "description")
    readonly_fields = (
        "account",
        "transaction_type",
        "amount",
        "transaction_date",
        "description",
    )
