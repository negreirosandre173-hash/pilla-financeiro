from datetime import date, time
from django import forms
from .models import CustoFixo, LancamentoDiario

class CustoFixoForm(forms.ModelForm):
    class Meta:
        model = CustoFixo
        exclude = ['usuario', 'atualizado_em']

class LancamentoDiarioForm(forms.ModelForm):
    class Meta:
        model = LancamentoDiario
        exclude = ['usuario']
        widgets = {
            'data': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'entrada': forms.TimeInput(attrs={'type': 'time'}),
            'saida': forms.TimeInput(attrs={'type': 'time'}),
            'repouso': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['data'].initial = date.today()
            self.fields['repouso'].initial = time(0, 0)
