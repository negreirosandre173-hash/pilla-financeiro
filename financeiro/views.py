from datetime import date, datetime
from decimal import Decimal
from django.db.models import Min, Max, Sum, Count
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import CustoFixo, LancamentoDiario, MetaUsuario
from .forms import CustoFixoForm, LancamentoDiarioForm

@login_required
def configurar_custos_fixos_view(request):
    custo_fixo = CustoFixo.objects.filter(usuario=request.user).first()
    if request.method == 'POST':
        form = CustoFixoForm(request.POST, instance=custo_fixo)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario = request.user
            obj.save()
            messages.success(request, 'Custos fixos salvos com sucesso!')
            return redirect('dashboard')
    else:
        form = CustoFixoForm(instance=custo_fixo)
    return render(request, 'financeiro/custos_fixos.html', {'form': form, 'custo_fixo': custo_fixo})

@login_required
def novo_lancamento_view(request):
    if request.method == 'POST':
        form = LancamentoDiarioForm(request.POST)
        if form.is_valid():
            data_lancamento = form.cleaned_data['data']
            existente = LancamentoDiario.objects.filter(
                usuario=request.user, data=data_lancamento
            ).first()

            if existente:
                messages.warning(request, 'Você já possui um lançamento nesta data. Editando o registro existente.')
                return redirect('editar_lancamento', pk=existente.pk)

            obj = form.save(commit=False)
            obj.usuario = request.user
            obj.save()
            verificar_meta_diaria(request, obj.valor_bruto)
            return redirect(f"/?filtro=dia&data={obj.data.strftime('%Y-%m-%d')}")
    else:
        # Busca o último lançamento do motorista para repetir combustível, valor e autonomia
        ultimo = LancamentoDiario.objects.filter(usuario=request.user).order_by('-data', '-id').first()
        dados_iniciais = {'data': date.today()}

        if ultimo:
            dados_iniciais.update({
                'tipo_combustivel': ultimo.tipo_combustivel,
                'valor_litro': ultimo.valor_litro,
                'autonomia_litro': ultimo.autonomia_litro,
                'valor_carga': ultimo.valor_carga,
                'autonomia_carga': ultimo.autonomia_carga,
            })

        form = LancamentoDiarioForm(initial=dados_iniciais)

    return render(request, 'financeiro/novo_lancamento.html', {'form': form})


@login_required
def editar_lancamento_view(request, pk):
    lancamento = get_object_or_404(LancamentoDiario, pk=pk, usuario=request.user)
    if request.method == 'POST':
        form = LancamentoDiarioForm(request.POST, instance=lancamento)
        if form.is_valid():
            obj = form.save()
            verificar_meta_diaria(request, obj.valor_bruto)
            return redirect(f"/?filtro=dia&data={obj.data.strftime('%Y-%m-%d')}")
    else:
        form = LancamentoDiarioForm(instance=lancamento)
    return render(request, 'financeiro/novo_lancamento.html', {'form': form, 'editando': True, 'lancamento': lancamento})


def formatar_horas(horas_dec):
    h_int = int(horas_dec)
    m_int = int(round((horas_dec - h_int) * 60))
    if m_int == 60:
        h_int += 1
        m_int = 0
    return f"{h_int:02d}h {m_int:02d}m"

@login_required
def dashboard_view(request):
    custo_fixo = CustoFixo.objects.filter(usuario=request.user).first()
    custo_fixo_diario = custo_fixo.custo_diario_total if custo_fixo else Decimal('0.00')

    if custo_fixo and custo_fixo.manutencao_mensal > 0:
        stats_km = LancamentoDiario.objects.filter(usuario=request.user).aggregate(
            total_km=Sum('km_diario'),
            total_dias=Count('id')
        )
        if stats_km['total_dias'] and stats_km['total_dias'] > 0 and stats_km['total_km'] > 0:
            media_km_dia = stats_km['total_km'] / Decimal(stats_km['total_dias'])
            km_mensal_estimado = media_km_dia * Decimal('26')
        else:
            km_mensal_estimado = Decimal('3000')
        custo_manutencao_por_km = custo_fixo.manutencao_mensal / km_mensal_estimado
    else:
        custo_manutencao_por_km = Decimal('0.15')

    limites = LancamentoDiario.objects.filter(usuario=request.user).aggregate(
        primeira_data=Min('data'),
        ultima_data=Max('data')
    )
    hoje = date.today()
    min_data_disponivel = limites['primeira_data'] or hoje
    max_data_disponivel = limites['ultima_data'] or hoje

    filtro = request.GET.get('filtro', 'dia')
    data_str = request.GET.get('data')
    inicio_str = request.GET.get('data_inicio')
    fim_str = request.GET.get('data_fim')

    try:
        data_ref = datetime.strptime(data_str, '%Y-%m-%d').date() if data_str else max_data_disponivel
    except ValueError:
        data_ref = max_data_disponivel

    try:
        data_inicio = datetime.strptime(inicio_str, '%Y-%m-%d').date() if inicio_str else min_data_disponivel
    except ValueError:
        data_inicio = min_data_disponivel

    try:
        data_fim = datetime.strptime(fim_str, '%Y-%m-%d').date() if fim_str else max_data_disponivel
    except ValueError:
        data_fim = max_data_disponivel

    if data_inicio < min_data_disponivel:
        data_inicio = min_data_disponivel
    if data_fim > max_data_disponivel:
        data_fim = max_data_disponivel
    if data_fim < data_inicio:
        data_fim = data_inicio

    contexto = {
        'filtro': filtro,
        'data_ref': data_ref,
        'data_inicio': data_inicio,
        'data_fim': data_fim,
        'min_data': min_data_disponivel,
        'max_data': max_data_disponivel,
        'custo_fixo': custo_fixo,
    }

    if filtro == 'dia':
        lancamento = LancamentoDiario.objects.filter(usuario=request.user, data=data_ref).first()
        if lancamento:
            bruto = lancamento.valor_bruto
            combustivel_apurado = lancamento.custo_combustivel_dia
            valor_unit_comb = lancamento.eletro_combustivel if lancamento.tipo_combustivel == 'eletrico' else lancamento.valor_litro
            liquido_so_combustivel = bruto - combustivel_apurado
            liquido_com_fixos = bruto - combustivel_apurado - lancamento.gastos_diarios - custo_fixo_diario
            caixinha_manutencao = (lancamento.km_diario * custo_manutencao_por_km).quantize(Decimal('0.01'))

            valor_por_km = (bruto / lancamento.km_diario).quantize(Decimal('0.01')) if lancamento.km_diario > 0 else Decimal('0.00')
            horas_dec = Decimal(str(lancamento.horas_trabalhadas_decimal))
            valor_por_hora = (bruto / horas_dec).quantize(Decimal('0.01')) if horas_dec > 0 else Decimal('0.00')

            if lancamento.tipo_combustivel == 'eletrico':
                autonomia_veiculo = lancamento.autonomia_carga
                unidade_autonomia = 'km/carga'
            else:
                autonomia_veiculo = lancamento.autonomia_litro
                unidade_autonomia = 'km/L'
                
            contexto['resultado_dia'] = {
                'lancamento': lancamento,
                'bruto': bruto,
                'km_rodado': lancamento.km_diario,
                'combustivel_apurado': combustivel_apurado,
                'gastos_rua': lancamento.gastos_diarios,
                'valor_unit_comb': valor_unit_comb,
                'autonomia_veiculo': autonomia_veiculo,
                'unidade_autonomia': unidade_autonomia,
                'horas': lancamento.horas_trabalhadas_formatada,
                'valor_por_km': valor_por_km,
                'valor_por_hora': valor_por_hora,
                'caixinha_manutencao': caixinha_manutencao,
                'liquido_so_combustivel': liquido_so_combustivel,
                'liquido_com_fixos': liquido_com_fixos,
            }
    else:
        lancamentos = list(LancamentoDiario.objects.filter(
            usuario=request.user,
            data__range=[data_inicio, data_fim]
        ))

        total_dias_intervalo = (data_fim - data_inicio).days + 1
        dias_trabalhados = len(lancamentos)
        dias_descanso = max(total_dias_intervalo - dias_trabalhados, 0)

        bruto_total = sum((l.valor_bruto for l in lancamentos), Decimal('0.00'))
        km_total = sum((l.km_diario for l in lancamentos), Decimal('0.00'))
        combustivel_total = sum((l.custo_combustivel_dia for l in lancamentos), Decimal('0.00'))
        outros_gastos_total = sum((l.gastos_diarios for l in lancamentos), Decimal('0.00'))
        horas_totais_dec = sum(l.horas_trabalhadas_decimal for l in lancamentos)

        custo_fixo_periodo = custo_fixo_diario * Decimal(total_dias_intervalo)
        liquido_total = bruto_total - combustivel_total - outros_gastos_total - custo_fixo_periodo
        caixinha_manutencao_periodo = (km_total * custo_manutencao_por_km).quantize(Decimal('0.01'))

        if dias_trabalhados > 0:
            media_km_dia = (km_total / Decimal(dias_trabalhados)).quantize(Decimal('0.01'))
            media_horas_dec = horas_totais_dec / dias_trabalhados
            media_diaria_bruta = (bruto_total / Decimal(dias_trabalhados)).quantize(Decimal('0.01'))
            media_diaria_liquida = (liquido_total / Decimal(dias_trabalhados)).quantize(Decimal('0.01'))
            valor_medio_km = (bruto_total / km_total).quantize(Decimal('0.01')) if km_total > 0 else Decimal('0.00')
            horas_totais_dec_num = Decimal(str(horas_totais_dec))
            valor_medio_hora = (bruto_total / horas_totais_dec_num).quantize(Decimal('0.01')) if horas_totais_dec_num > 0 else Decimal('0.00')
        else:
            media_km_dia = Decimal('0.00')
            media_horas_dec = 0.0
            media_diaria_bruta = Decimal('0.00')
            media_diaria_liquida = Decimal('0.00')
            valor_medio_km = Decimal('0.00')
            valor_medio_hora = Decimal('0.00')

        lancamentos_detalhados = []
        for l in lancamentos:
            h_dec = Decimal(str(l.horas_trabalhadas_decimal))
            v_km = (l.valor_bruto / l.km_diario).quantize(Decimal('0.01')) if l.km_diario > 0 else Decimal('0.00')
            v_hora = (l.valor_bruto / h_dec).quantize(Decimal('0.01')) if h_dec > 0 else Decimal('0.00')

            comb_dia = l.custo_combustivel_dia
            desconto_total = (comb_dia + l.gastos_diarios + custo_fixo_diario).quantize(Decimal('0.01'))
            v_liq = (l.valor_bruto - desconto_total).quantize(Decimal('0.01'))

            lancamentos_detalhados.append({
                'id': l.id,
                'data': l.data,
                'bruto': l.valor_bruto,
                'km': l.km_diario,
                'horas': l.horas_trabalhadas_formatada,
                'valor_km': v_km,
                'valor_hora': v_hora,
                'combustivel': comb_dia,
                'desconto_total': desconto_total,
                'liquido': v_liq,
            })

        contexto['resultado_periodo'] = {
            'inicio': data_inicio,
            'fim': data_fim,
            'bruto_total': bruto_total,
            'liquido_total': liquido_total,
            'km_total': km_total,
            'combustivel_total': combustivel_total,
            'outros_gastos_total': outros_gastos_total,
            'custo_fixo_periodo': custo_fixo_periodo,
            'caixinha_manutencao': caixinha_manutencao_periodo,
            'horas_formatada': formatar_horas(horas_totais_dec),
            'media_km_dia': media_km_dia,
            'valor_medio_km': valor_medio_km,
            'media_horas_formatada': formatar_horas(media_horas_dec),
            'valor_medio_hora': valor_medio_hora,
            'media_diaria_bruta': media_diaria_bruta,
            'media_diaria_liquida': media_diaria_liquida,
            'dias_trabalhados': dias_trabalhados,
            'dias_descanso': dias_descanso,
            'lancamentos': lancamentos,
            'lancamentos_detalhados': lancamentos_detalhados,
        }

    return render(request, 'financeiro/dashboard.html', contexto)

@login_required
def metas_view(request):
    custo_fixo = CustoFixo.objects.filter(usuario=request.user).first()
    custo_mensal_fixo = custo_fixo.custo_mensal_total if custo_fixo else Decimal('0.00')
    custo_diario_fixo = custo_fixo.custo_diario_total if custo_fixo else Decimal('0.00')

    meta_obj, _ = MetaUsuario.objects.get_or_create(usuario=request.user)

    if request.method == 'POST':
        try:
            meta_semanal = Decimal(request.POST.get('meta_semanal', '1500').replace(',', '.')).quantize(Decimal('0.01'))
            dias_semana = int(request.POST.get('dias_semana', '6'))
            km_dia = Decimal(request.POST.get('km_dia', '150').replace(',', '.')).quantize(Decimal('0.01'))
            horas_dia = Decimal(request.POST.get('horas_dia', '8').replace(',', '.')).quantize(Decimal('0.01'))

            meta_obj.meta_semanal = max(meta_semanal, Decimal('0.01'))
            meta_obj.dias_semana = max(min(dias_semana, 7), 1)
            meta_obj.km_dia = max(km_dia, Decimal('0.10'))
            meta_obj.horas_dia = max(min(horas_dia, Decimal('24.00')), Decimal('0.50'))
            meta_obj.save()
            return redirect('metas')
        except Exception:
            messages.error(request, 'Verifique os valores informados na meta.')

    meta_semanal = meta_obj.meta_semanal
    dias_semana = meta_obj.dias_semana
    km_dia = meta_obj.km_dia
    horas_dia = meta_obj.horas_dia

    lancamentos = list(LancamentoDiario.objects.filter(usuario=request.user))
    bruto_hist = sum((l.valor_bruto for l in lancamentos), Decimal('0.00'))
    km_hist = sum((l.km_diario for l in lancamentos), Decimal('0.00'))
    comb_hist = sum((l.custo_combustivel_dia for l in lancamentos), Decimal('0.00'))
    horas_hist = Decimal(str(sum(l.horas_trabalhadas_decimal for l in lancamentos)))

    media_hora_real = (bruto_hist / horas_hist).quantize(Decimal('0.01')) if horas_hist > 0 else Decimal('30.00')
    media_km_real = (bruto_hist / km_hist).quantize(Decimal('0.01')) if km_hist > 0 else Decimal('1.80')
    custo_comb_por_km = (comb_hist / km_hist).quantize(Decimal('0.0001')) if km_hist > 0 else Decimal('0.35')

    # --- CÁLCULOS DIÁRIOS ---
    meta_diaria = (meta_semanal / Decimal(dias_semana)).quantize(Decimal('0.01'))
    combustivel_diario = (km_dia * custo_comb_por_km).quantize(Decimal('0.01'))
    liquido_diario_real = (meta_diaria - combustivel_diario - custo_diario_fixo).quantize(Decimal('0.01'))

    # --- CÁLCULOS SEMANAIS (Descontando o custo fixo total da semana = 7 dias) ---
    km_semanal = (km_dia * Decimal(dias_semana)).quantize(Decimal('0.01'))
    horas_semanal_dec = float(horas_dia * Decimal(dias_semana))

    valor_km_minimo = (meta_diaria / km_dia).quantize(Decimal('0.01')) if km_dia > 0 else Decimal('0.00')
    valor_hora_minimo = (meta_diaria / horas_dia).quantize(Decimal('0.01'))

    combustivel_semanal = (km_semanal * custo_comb_por_km).quantize(Decimal('0.01'))
    custo_semanal_fixo = ((custo_mensal_fixo / Decimal('30')) * Decimal('7')).quantize(Decimal('0.01')) if custo_mensal_fixo > 0 else Decimal('0.00')
    liquido_semanal_real = (meta_semanal - combustivel_semanal - custo_semanal_fixo).quantize(Decimal('0.01'))

    # --- CÁLCULOS MENSAIS (Padrão comercial de 30 dias = 30 / 7 semanas) ---
    fator_mes = Decimal('30') / Decimal('7')
    bruto_mensal = (meta_semanal * fator_mes).quantize(Decimal('0.01'))
    km_mensal = (km_semanal * fator_mes).quantize(Decimal('0.01'))
    combustivel_mensal = (combustivel_semanal * fator_mes).quantize(Decimal('0.01'))
    liquido_mensal_real = (bruto_mensal - combustivel_mensal - custo_mensal_fixo).quantize(Decimal('0.01'))

    # --- PROGRESSO DA META MENSAL (MÊS ATUAL OU SELECIONADO NO GRÁFICO) ---
    hoje = date.today()
    mes_param = request.GET.get('mes')

    if mes_param:
        try:
            ano_ref, mes_ref = map(int, mes_param.split('-'))
        except ValueError:
            ano_ref, mes_ref = hoje.year, hoje.month
    else:
        ano_ref, mes_ref = hoje.year, hoje.month

    mes_selecionado_str = f"{ano_ref:04d}-{mes_ref:02d}"

    apurado_mes = LancamentoDiario.objects.filter(
        usuario=request.user,
        data__year=ano_ref,
        data__month=mes_ref
    ).aggregate(total=Sum('valor_bruto'))['total'] or Decimal('0.00')

    if bruto_mensal > 0:
        percentual_mes = ((apurado_mes / bruto_mensal) * Decimal('100')).quantize(Decimal('0.1'))
    else:
        percentual_mes = Decimal('0.0')

    percentual_barra = min(percentual_mes, Decimal('100.0'))
    perimetro_svg = Decimal('439.82')
    dash_offset = (perimetro_svg - (perimetro_svg * percentual_barra / Decimal('100'))).quantize(Decimal('0.01'))

    faltam_mes = max(bruto_mensal - apurado_mes, Decimal('0.00')).quantize(Decimal('0.01'))
    excedente_mes = max(apurado_mes - bruto_mensal, Decimal('0.00')).quantize(Decimal('0.01'))
    meta_mensal_batida = apurado_mes >= bruto_mensal and bruto_mensal > 0

    contexto = {
        'meta_semanal': meta_semanal,
        'dias_semana': dias_semana,
        'km_dia': km_dia,
        'horas_dia': horas_dia,
        'media_hora_real': media_hora_real,
        'media_km_real': media_km_real,
        'progresso_mes': {
            'mes_selecionado': mes_selecionado_str,
            'apurado': apurado_mes,
            'meta': bruto_mensal,
            'percentual': percentual_mes,
            'dash_offset': str(dash_offset).replace(',', '.'),
            'faltam': faltam_mes,
            'excedente': excedente_mes,
            'meta_batida': meta_mensal_batida,
        },
        'resultado': {
            # Diário
            'meta_diaria': meta_diaria,
            'combustivel_diario': combustivel_diario,
            'custo_diario_fixo': custo_diario_fixo,
            'liquido_diario_real': liquido_diario_real,
            
            # Semanal
            'km_semanal': km_semanal,
            'valor_km_minimo': valor_km_minimo,
            'valor_hora_minimo': valor_hora_minimo,
            'horas_semana': formatar_horas(horas_semanal_dec),
            'combustivel_semanal': combustivel_semanal,
            'custo_semanal_fixo': custo_semanal_fixo,
            'liquido_semanal_real': liquido_semanal_real,
            
            # Mensal
            'bruto_mensal': bruto_mensal,
            'km_mensal': km_mensal,
            'combustivel_mensal': combustivel_mensal,
            'custo_mensal_fixo': custo_mensal_fixo,
            'liquido_mensal_real': liquido_mensal_real,
        }
    }
    return render(request, 'financeiro/metas.html', contexto)







def verificar_meta_diaria(request, valor_bruto):
    """Compara o valor apurado no dia com a meta diária configurada pelo motorista."""
    meta_obj = MetaUsuario.objects.filter(usuario=request.user).first()
    if not meta_obj or not meta_obj.dias_semana:
        return

    meta_diaria = (meta_obj.meta_semanal / Decimal(meta_obj.dias_semana)).quantize(Decimal('0.01'))
    if meta_diaria <= 0:
        return

    if valor_bruto >= meta_diaria:
        excedente = (valor_bruto - meta_diaria).quantize(Decimal('0.01'))
        if excedente > 0:
            messages.success(
                request,
                f"Meta atingida! Você apurando R$ {valor_bruto} (R$ {excedente} a mais da sua meta R$ {meta_diaria})."
            )
        else:
            messages.success(
                request,
                f" Meta batida R$ {meta_diaria}!"
            )
    else:
        percentual = int((valor_bruto / meta_diaria) * 100)
        faltou = (meta_diaria - valor_bruto).quantize(Decimal('0.01'))
        messages.info(
            request,
            f"Lançamento salvo! Você atingiu {percentual}% da meta diária (faltaram R$ {faltou} para R$ {meta_diaria})."
        )
