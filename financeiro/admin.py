from django.contrib import admin
from .models import CustoFixo, LancamentoDiario

@admin.register(CustoFixo)
class CustoFixoAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo_veiculo', 'modelo', 'ano', 'custo_mensal_total', 'custo_diario_total', 'atualizado_em']
    list_filter = ['tipo_veiculo']
    search_fields = ['usuario__email', 'modelo']
    readonly_fields = ['manutencao_mensal', 'ipva_mensal', 'custo_mensal_total', 'custo_diario_total', 'atualizado_em']

@admin.register(LancamentoDiario)
class LancamentoDiarioAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'data', 'tipo_combustivel', 'valor_bruto', 'km_diario', 'custo_combustivel_dia', 'horas_trabalhadas_formatada']
    list_filter = ['tipo_combustivel', 'data']
    search_fields = ['usuario__email']
    date_hierarchy = 'data'
