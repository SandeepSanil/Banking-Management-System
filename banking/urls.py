from django.urls import path

from . import views

app_name = "banking"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/new/", views.customer_create, name="customer_create"),
    path("customers/<int:customer_id>/", views.customer_detail, name="customer_detail"),
    path("customers/<int:customer_id>/edit/", views.customer_edit, name="customer_edit"),
    path(
        "customers/<int:customer_id>/delete/",
        views.customer_delete,
        name="customer_delete",
    ),
    path("accounts/", views.account_list, name="account_list"),
    path("accounts/new/", views.account_create, name="account_create"),
    path("accounts/<int:account_id>/", views.account_detail, name="account_detail"),
    path("accounts/<int:account_id>/edit/", views.account_edit, name="account_edit"),
    path(
        "accounts/<int:account_id>/delete/",
        views.account_delete,
        name="account_delete",
    ),
    path(
        "accounts/<int:account_id>/statement/",
        views.account_statement,
        name="account_statement",
    ),
    path("deposits/new/", views.deposit, name="deposit"),
    path("withdrawals/new/", views.withdrawal, name="withdrawal"),
    path("transfers/new/", views.transfer, name="transfer"),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path(
        "transactions/<int:transaction_id>/",
        views.transaction_detail,
        name="transaction_detail",
    ),
    path("reports/", views.reports, name="reports"),
]
