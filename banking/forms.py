from decimal import Decimal

from django import forms

from .models import Account, Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ("customer_name", "email", "phone", "address")
        widgets = {
            "customer_name": forms.TextInput(attrs={"placeholder": "Full name"}),
            "email": forms.EmailInput(attrs={"placeholder": "name@example.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "Phone number"}),
            "address": forms.Textarea(attrs={"rows": 3, "placeholder": "Address"}),
        }

    def clean_customer_name(self):
        value = self.cleaned_data["customer_name"].strip()
        if not value:
            raise forms.ValidationError("Enter a customer name.")
        return value

    def clean_email(self):
        return self.cleaned_data.get("email") or None


class AccountForm(forms.ModelForm):
    account_type = forms.ChoiceField(choices=Account.ACCOUNT_TYPES)
    account_status = forms.ChoiceField(choices=Account.STATUSES)

    class Meta:
        model = Account
        fields = ("customer", "account_type", "account_status")
        widgets = {
            "customer": forms.Select(),
            "account_type": forms.Select(choices=Account.ACCOUNT_TYPES),
            "account_status": forms.Select(choices=Account.STATUSES),
        }


class AmountForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=Account.objects.none(), label="Account"
    )
    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Enter a positive amount with up to two decimal places.",
    )
    description = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Optional note"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = Account.objects.filter(
            account_status="Active"
        ).select_related("customer").order_by("account_number")


class TransferForm(forms.Form):
    source_account = forms.ModelChoiceField(
        queryset=Account.objects.none(), label="From account"
    )
    destination_account = forms.ModelChoiceField(
        queryset=Account.objects.none(), label="To account"
    )
    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Enter a positive amount with up to two decimal places.",
    )
    description = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Optional transfer note"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_accounts = Account.objects.filter(
            account_status="Active"
        ).select_related("customer").order_by("account_number")
        self.fields["source_account"].queryset = active_accounts
        self.fields["destination_account"].queryset = active_accounts

    def clean(self):
        cleaned_data = super().clean()
        source = cleaned_data.get("source_account")
        destination = cleaned_data.get("destination_account")
        if source and destination and source.pk == destination.pk:
            raise forms.ValidationError("Choose two different accounts.")
        return cleaned_data
