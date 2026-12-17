from decimal import Decimal
from datetime import datetime, date
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from datetime import datetime, date, timedelta


class CustoFixo(models.Model):
    TIPO_VEICULO = [
        ('carro', 'Carro'),
        ('moto', 'Moto'),
    ]

    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='custo_fixo')
    tipo_veiculo = models.CharField('Veículo', max_length=10, choices=TIPO_VEICULO)
    modelo = models.CharField('Modelo', max_length=100)
    ano = models.PositiveIntegerField('Ano')
    tabela_fipe = models.DecimalField('Tabela FIPE (R$)', max_digits=10, decimal_places=2)
    
    # Campos opcionais (podem receber null)
    parcela_mensal = models.DecimalField('Parcela Mensal (R$)', max_digits=10, decimal_places=2, null=True, blank=True)
    manutencao_6_meses = models.DecimalField('Manutenção últimos 6 meses (R$)', max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Campos obrigatórios mensais/anuais
    ipva_licenciamento_anual = models.DecimalField('IPVA + Licenciamento Anual (R$)', max_digits=10, decimal_places=2)
    plano_internet_mensal = models.DecimalField('Plano de Internet Mensal (R$)', max_digits=10, decimal_places=2)
    inss_mensal = models.DecimalField('INSS Mensal (R$)', max_digits=10, decimal_places=2, null=True, blank=True)

    atualizado_em = models.DateTimeField(auto_now=True)

    @property
    def manutencao_mensal(self):
        if self.manutencao_6_meses:
            return (self.manutencao_6_meses / Decimal('6')).quantize(Decimal('0.01'))
        return Decimal('0.00')

    @property
    def manutencao_diaria(self):
        """Valor diário a separar para a caixinha de manutenção"""
        if self.manutencao_6_meses:
            return (self.manutencao_6_meses / Decimal('6') / Decimal('30')).quantize(Decimal('0.01'))
        return Decimal('0.00')


    @property
    def ipva_mensal(self):
        return (self.ipva_licenciamento_anual / Decimal('12')).quantize(Decimal('0.01'))

    @property
    def custo_mensal_total(self):
        """
        parcela mensal + (manutencao_6_meses / 6) + (ipva_licenciamento / 12) + plano_internet + inss
        """
        parcela = self.parcela_mensal or Decimal('0.00')
        inss = self.inss_mensal or Decimal('0.00')
        total = parcela + self.manutencao_mensal + self.ipva_mensal + self.plano_internet_mensal + inss
        return total.quantize(Decimal('0.01'))

    @property
    def custo_diario_total(self):
        """
        (parcela / 30) + ((manutencao_6_meses / 6) / 30) + ((ipva_licenciamento / 12) / 30) + (plano_internet / 30) + (inss / 30)
        """
        parcela_dia = (self.parcela_mensal or Decimal('0.00')) / Decimal('30')
        manutencao_dia = (self.manutencao_6_meses / Decimal('6') / Decimal('30')) if self.manutencao_6_meses else Decimal('0.00')
        ipva_dia = (self.ipva_licenciamento_anual / Decimal('12')) / Decimal('30')
        internet_dia = self.plano_internet_mensal / Decimal('30')
        inss_dia = (self.inss_mensal or Decimal('0.00')) / Decimal('30')

        total_diario = parcela_dia + manutencao_dia + ipva_dia + internet_dia + inss_dia
        return total_diario.quantize(Decimal('0.01'))




class LancamentoDiario(models.Model):
    TIPO_COMBUSTIVEL = [
        ('', 'Opções'),
        ('gasolina', 'Gasolina'),
        ('etanol', 'Etanol'),
        ('eletrico', 'Elétrico'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lancamentos')
    data = models.DateField('Data do Dia', default=date.today)
    tipo_combustivel = models.CharField('Combustível ou Energia?', max_length=15, choices=TIPO_COMBUSTIVEL)

    # Se Gasolina ou Etanol
    valor_litro = models.DecimalField('Qual o Valor do Litro (R$)?', max_digits=6, decimal_places=2, null=True, blank=True)
    autonomia_litro = models.DecimalField('Qual Autonomia por Litro (km/L)?', max_digits=6, decimal_places=2, null=True, blank=True)

    # Se Elétrico
    valor_carga = models.DecimalField('Qual o Valor por Carga (R$)?', max_digits=6, decimal_places=2, null=True, blank=True)
    autonomia_carga = models.DecimalField('Qual Autonomia total por Carga (km)?', max_digits=6, decimal_places=2, null=True, blank=True)

    # Turno Simplificado (Entrada, Saída e Repouso)
    entrada = models.TimeField('Que horas Entrou?')
    saida = models.TimeField('Que horas Encerrou?')
    repouso = models.TimeField('Quantas Horas de intervalo?', null=True, blank=True)

    # Outros Dados
    valor_bruto = models.DecimalField('Quanto você apurou (R$)?', max_digits=10, decimal_places=2)
    km_diario = models.DecimalField('Quantos KM Rodou?', max_digits=8, decimal_places=2)
    gastos_diarios = models.DecimalField('Gastos na Rua (R$)', max_digits=10, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ['-data']
        unique_together = ['usuario', 'data']

    def clean(self):
        if self.tipo_combustivel in ['gasolina', 'etanol']:
            if not self.valor_litro or not self.autonomia_litro or self.autonomia_litro <= 0:
                raise ValidationError('Informe o valor do litro e a autonomia (km/L) maior que zero.')
        elif self.tipo_combustivel == 'eletrico':
            if not self.valor_carga or not self.autonomia_carga or self.autonomia_carga <= 0:
                raise ValidationError('Informe o valor por carga e a autonomia por carga (km) maior que zero.')

    @property
    def eletro_combustivel(self):
        if self.tipo_combustivel == 'eletrico' and self.valor_carga and self.autonomia_carga:
            return (self.valor_carga / self.autonomia_carga).quantize(Decimal('0.0001'))
        return Decimal('0.0000')

    @property
    def custo_combustivel_dia(self):
        if self.tipo_combustivel in ['gasolina', 'etanol']:
            if self.autonomia_litro and self.valor_litro:
                return ((self.km_diario / self.autonomia_litro) * self.valor_litro).quantize(Decimal('0.01'))
        elif self.tipo_combustivel == 'eletrico':
            return (self.eletro_combustivel * self.km_diario).quantize(Decimal('0.01'))
        return Decimal('0.00')

    @property
    def horas_trabalhadas_decimal(self):
        """Calcula (saida - entrada) - repouso em horas decimais"""
        if not self.entrada or not self.saida:
            return 0.0

        hoje = date.today()
        dt_entrada = datetime.combine(hoje, self.entrada)
        dt_saida = datetime.combine(hoje, self.saida)

        # Se virou a meia-noite (ex: entrou 22:00 e saiu 04:00)
        if dt_saida < dt_entrada:
            dt_saida += timedelta(days=1)

        segundos_trabalhados = (dt_saida - dt_entrada).total_seconds()

        if self.repouso:
            segundos_repouso = (self.repouso.hour * 3600) + (self.repouso.minute * 60) + self.repouso.second
            segundos_trabalhados = max(segundos_trabalhados - segundos_repouso, 0)

        return round(segundos_trabalhados / 3600, 2)

    @property
    def horas_trabalhadas_formatada(self):
        horas_dec = self.horas_trabalhadas_decimal
        horas = int(horas_dec)
        minutos = int(round((horas_dec - horas) * 60))
        return f"{horas:02d}h {minutos:02d}m"

    def __str__(self):
        return f"{self.usuario.email} - {self.data} - R$ {self.valor_bruto}"


class MetaUsuario(models.Model):
    usuario = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='meta')
    meta_semanal = models.DecimalField('Meta Bruta Semanal (R$)', max_digits=10, decimal_places=2, default=Decimal('1500.00'))
    dias_semana = models.PositiveSmallIntegerField('Dias Trabalhados na Semana', default=6)
    km_dia = models.DecimalField('KM Previsto por Dia', max_digits=8, decimal_places=2, default=Decimal('150.00'))
    horas_dia = models.DecimalField('Horas Trabalhadas por Dia', max_digits=4, decimal_places=2, default=Decimal('8.00'))
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.usuario.email} - Meta R$ {self.meta_semanal}/semana"
