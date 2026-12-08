from django.db import models
from django.utils import timezone


class Customer(models.Model):
    customer_id = models.AutoField(primary_key=True)
    customer_name = models.CharField(max_length=150)
    email = models.EmailField(max_length=100, unique=True, null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True, default=timezone.now)

    class Meta:
        managed = False
        db_table = "customers"
        ordering = ["customer_name", "customer_id"]

    def __str__(self):
        return self.customer_name


class Account(models.Model):
    ACCOUNT_TYPES = [("Savings", "Savings"), ("Current", "Current")]
    STATUSES = [("Active", "Active"), ("Inactive", "Inactive")]

    account_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(
        Customer, models.DO_NOTHING, db_column="customer_id", related_name="accounts"
    )
    account_number = models.CharField(max_length=20, unique=True)
    account_type = models.CharField(max_length=30)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    account_status = models.CharField(max_length=20, null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True, default=timezone.now)

    class Meta:
        managed = False
        db_table = "accounts"
        ordering = ["account_number"]

    def __str__(self):
        return f"{self.account_number} ({self.customer.customer_name})"


class Transaction(models.Model):
    transaction_id = models.AutoField(primary_key=True)
    account = models.ForeignKey(
        Account, models.DO_NOTHING, db_column="account_id", related_name="transactions"
    )
    transaction_type = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_date = models.DateTimeField(null=True, blank=True, default=timezone.now)
    description = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "transactions"
        ordering = ["-transaction_date", "-transaction_id"]

    def __str__(self):
        return f"{self.transaction_type} - {self.amount}"
