import secrets
import uuid
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AccountForm, AmountForm, CustomerForm, TransferForm
from .models import Account, Customer, Transaction

MAX_ACCOUNT_BALANCE = Decimal("9999999999.99")


def _make_account_number():
    for _ in range(10):
        candidate = f"SIM{secrets.randbelow(10**13):013d}"
        if not Account.objects.filter(account_number=candidate).exists():
            return candidate
    raise RuntimeError("Could not generate a unique simulated account number.")


def dashboard(request):
    totals = Transaction.objects.aggregate(
        deposits=Sum("amount", filter=Q(transaction_type="Deposit")),
        withdrawals=Sum("amount", filter=Q(transaction_type="Withdrawal")),
    )
    context = {
        "customer_count": Customer.objects.count(),
        "account_count": Account.objects.count(),
        "total_balance": Account.objects.aggregate(total=Sum("balance"))["total"]
        or Decimal("0.00"),
        "deposit_total": totals["deposits"] or Decimal("0.00"),
        "withdrawal_total": totals["withdrawals"] or Decimal("0.00"),
        "transaction_count": Transaction.objects.count(),
        "active_count": Account.objects.filter(account_status="Active").count(),
        "inactive_count": Account.objects.filter(account_status="Inactive").count(),
        "recent_transactions": Transaction.objects.select_related(
            "account", "account__customer"
        )[:8],
    }
    return render(request, "banking/dashboard.html", context)


def customer_list(request):
    query = request.GET.get("q", "").strip()
    customers = Customer.objects.annotate(account_count=Count("accounts"))
    if query:
        customers = customers.filter(
            Q(customer_name__icontains=query) | Q(phone__icontains=query)
        )
    return render(
        request,
        "banking/customer_list.html",
        {"customers": customers, "query": query},
    )


def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        messages.success(request, "Customer added successfully.")
        return redirect("banking:customer_detail", customer_id=customer.pk)
    return render(
        request,
        "banking/form_page.html",
        {"form": form, "title": "Add customer", "back_url": "banking:customer_list"},
    )


def customer_detail(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    accounts = customer.accounts.all()
    return render(
        request,
        "banking/customer_detail.html",
        {"customer": customer, "accounts": accounts},
    )


def customer_edit(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Customer details updated.")
        return redirect("banking:customer_detail", customer_id=customer.pk)
    return render(
        request,
        "banking/form_page.html",
        {
            "form": form,
            "title": "Edit customer",
            "back_url": "banking:customer_detail",
            "back_kwargs": {"customer_id": customer.pk},
        },
    )


@require_POST
def customer_delete(request, customer_id):
    customer = get_object_or_404(Customer, pk=customer_id)
    if customer.accounts.exists():
        messages.error(request, "This customer has accounts and cannot be deleted.")
        return redirect("banking:customer_detail", customer_id=customer.pk)
    customer.delete()
    messages.success(request, "Customer deleted.")
    return redirect("banking:customer_list")


def account_list(request):
    query = request.GET.get("q", "").strip()
    accounts = Account.objects.select_related("customer")
    if query:
        accounts = accounts.filter(
            Q(account_number__icontains=query)
            | Q(customer__customer_name__icontains=query)
        )
    return render(
        request,
        "banking/account_list.html",
        {"accounts": accounts, "query": query},
    )


def account_create(request):
    form = AccountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        account = form.save(commit=False)
        account.account_number = _make_account_number()
        account.balance = Decimal("0.00")
        account.save(force_insert=True)
        messages.success(
            request, f"Simulated account {account.account_number} created."
        )
        return redirect("banking:account_detail", account_id=account.pk)
    return render(
        request,
        "banking/form_page.html",
        {"form": form, "title": "Create account", "back_url": "banking:account_list"},
    )


def account_detail(request, account_id):
    account = get_object_or_404(
        Account.objects.select_related("customer"), pk=account_id
    )
    recent_transactions = account.transactions.all()[:10]
    return render(
        request,
        "banking/account_detail.html",
        {"account": account, "recent_transactions": recent_transactions},
    )


def account_edit(request, account_id):
    account = get_object_or_404(Account, pk=account_id)
    form = AccountForm(request.POST or None, instance=account)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Account details updated.")
        return redirect("banking:account_detail", account_id=account.pk)
    return render(
        request,
        "banking/form_page.html",
        {
            "form": form,
            "title": "Edit account",
            "back_url": "banking:account_detail",
            "back_kwargs": {"account_id": account.pk},
        },
    )


@require_POST
def account_delete(request, account_id):
    account = get_object_or_404(Account, pk=account_id)
    if account.transactions.exists():
        messages.error(
            request, "This account has transaction history and cannot be deleted."
        )
        return redirect("banking:account_detail", account_id=account.pk)
    account.delete()
    messages.success(request, "Account deleted.")
    return redirect("banking:account_list")


def _process_single_account_transaction(request, transaction_type, page_title):
    form = AmountForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        submitted_account = form.cleaned_data["account"]
        amount = form.cleaned_data["amount"]
        description = form.cleaned_data["description"].strip()
        with transaction.atomic():
            account = (
                Account.objects.select_for_update()
                .select_related("customer")
                .get(pk=submitted_account.pk)
            )
            if account.account_status != "Active":
                messages.error(request, "Only active accounts can transact.")
                return redirect(f"banking:{transaction_type.lower()}")
            if transaction_type == "Withdrawal" and account.balance < amount:
                form.add_error("amount", "This amount exceeds the available balance.")
            elif (
                transaction_type == "Deposit"
                and account.balance + amount > MAX_ACCOUNT_BALANCE
            ):
                form.add_error("amount", "This deposit exceeds the account balance limit.")
            else:
                if transaction_type == "Deposit":
                    account.balance += amount
                else:
                    account.balance -= amount
                account.save(update_fields=["balance"])
                Transaction.objects.create(
                    account=account,
                    transaction_type=transaction_type,
                    amount=amount,
                    description=description or f"Simulated {transaction_type.lower()}",
                )
                messages.success(
                    request,
                    f"Simulated {transaction_type.lower()} of {amount:.2f} "
                    f"completed for account {account.account_number}.",
                )
                return redirect("banking:account_detail", account_id=account.pk)
    return render(
        request,
        "banking/amount_form.html",
        {"form": form, "title": page_title, "transaction_type": transaction_type},
    )


def deposit(request):
    return _process_single_account_transaction(request, "Deposit", "Make a deposit")


def withdrawal(request):
    return _process_single_account_transaction(request, "Withdrawal", "Make a withdrawal")


def transfer(request):
    form = TransferForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        source_id = form.cleaned_data["source_account"].pk
        destination_id = form.cleaned_data["destination_account"].pk
        amount = form.cleaned_data["amount"]
        note = form.cleaned_data["description"].strip()
        with transaction.atomic():
            locked_accounts = list(
                Account.objects.select_for_update()
                .filter(pk__in=[source_id, destination_id])
                .order_by("pk")
            )
            accounts = {account.pk: account for account in locked_accounts}
            source = accounts.get(source_id)
            destination = accounts.get(destination_id)
            if source is None or destination is None:
                form.add_error(None, "One of the selected accounts no longer exists.")
            elif source.account_status != "Active" or destination.account_status != "Active":
                form.add_error(None, "Both accounts must be active to transfer.")
            elif source.pk == destination.pk:
                form.add_error(None, "Choose two different accounts.")
            elif source.balance < amount:
                form.add_error("amount", "This amount exceeds the available balance.")
            elif destination.balance + amount > MAX_ACCOUNT_BALANCE:
                form.add_error(
                    "amount", "This transfer exceeds the destination account limit."
                )
            else:
                reference = uuid.uuid4().hex[:10].upper()
                source.balance -= amount
                destination.balance += amount
                source.save(update_fields=["balance"])
                destination.save(update_fields=["balance"])
                Transaction.objects.bulk_create(
                    [
                        Transaction(
                            account=source,
                            transaction_type="Transfer Out",
                            amount=amount,
                            description=(
                                f"To {destination.account_number} · Ref {reference}"
                                + (f" · {note}" if note else "")
                            ),
                        ),
                        Transaction(
                            account=destination,
                            transaction_type="Transfer In",
                            amount=amount,
                            description=(
                                f"From {source.account_number} · Ref {reference}"
                                + (f" · {note}" if note else "")
                            ),
                        ),
                    ]
                )
                messages.success(
                    request,
                    f"Simulated transfer of {amount:.2f} completed. "
                    f"Reference: {reference}.",
                )
                return redirect("banking:account_detail", account_id=source.pk)
    return render(
        request, "banking/transfer_form.html", {"form": form, "title": "Transfer"}
    )


def transaction_list(request):
    transactions = Transaction.objects.select_related(
        "account", "account__customer"
    )
    kind = request.GET.get("type", "").strip()
    account_number = request.GET.get("account", "").strip()
    start_date = request.GET.get("from", "").strip()
    end_date = request.GET.get("to", "").strip()
    date_field = forms.DateField()

    if kind == "Transfer":
        transactions = transactions.filter(
            transaction_type__in=["Transfer In", "Transfer Out"]
        )
    elif kind in {"Deposit", "Withdrawal"}:
        transactions = transactions.filter(transaction_type=kind)
    if account_number:
        transactions = transactions.filter(
            account__account_number__icontains=account_number
        )
    if start_date:
        try:
            transactions = transactions.filter(
                transaction_date__date__gte=date_field.clean(start_date)
            )
        except forms.ValidationError:
            messages.warning(request, "The starting date was invalid and ignored.")
            start_date = ""
    if end_date:
        try:
            transactions = transactions.filter(
                transaction_date__date__lte=date_field.clean(end_date)
            )
        except forms.ValidationError:
            messages.warning(request, "The ending date was invalid and ignored.")
            end_date = ""
    sort = request.GET.get("sort", "-transaction_date")
    if sort not in {"transaction_date", "-transaction_date"}:
        sort = "-transaction_date"
    transactions = transactions.order_by(sort, "-transaction_id")
    return render(
        request,
        "banking/transaction_list.html",
        {
            "transactions": transactions,
            "selected_type": kind,
            "account_number": account_number,
            "start_date": start_date,
            "end_date": end_date,
            "sort": sort,
        },
    )


def transaction_detail(request, transaction_id):
    item = get_object_or_404(
        Transaction.objects.select_related("account", "account__customer"),
        pk=transaction_id,
    )
    return render(request, "banking/transaction_detail.html", {"item": item})


def account_statement(request, account_id):
    account = get_object_or_404(
        Account.objects.select_related("customer"), pk=account_id
    )
    transactions = account.transactions.all()
    return render(
        request,
        "banking/account_statement.html",
        {"account": account, "transactions": transactions},
    )


def reports(request):
    totals = Transaction.objects.aggregate(
        deposits=Sum("amount", filter=Q(transaction_type="Deposit")),
        withdrawals=Sum("amount", filter=Q(transaction_type="Withdrawal")),
    )
    return render(
        request,
        "banking/reports.html",
        {
            "customer_count": Customer.objects.count(),
            "active_count": Account.objects.filter(account_status="Active").count(),
            "deposit_total": totals["deposits"] or Decimal("0.00"),
            "withdrawal_total": totals["withdrawals"] or Decimal("0.00"),
            "account_types": Account.objects.values("account_type")
            .annotate(total=Count("account_id"))
            .order_by("account_type"),
            "recent_transactions": Transaction.objects.select_related(
                "account", "account__customer"
            )[:8],
            "highest_balance_accounts": Account.objects.select_related(
                "customer"
            ).order_by("-balance")[:5],
        },
    )
