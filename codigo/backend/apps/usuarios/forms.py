from django.contrib.auth.forms import AuthenticationForm


class AccesoForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {
                "class": "form-control",
                "inputmode": "email",
                "autocomplete": "username",
                "placeholder": "nombre@doma.com",
            }
        )
        self.fields["password"].widget.attrs["class"] = "form-control"

    def clean_username(self):
        return self.cleaned_data["username"].lower()
