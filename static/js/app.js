document.addEventListener('DOMContentLoaded', function () {
    // Alternar Tema Escuro / Claro
    const btnTema = document.getElementById('btn-tema');
    if (localStorage.getItem('pilla_tema') === 'light') {
        document.body.classList.add('light-mode');
    }
    if (btnTema) {
        btnTema.addEventListener('click', function () {
            document.body.classList.toggle('light-mode');
            const modoClaro = document.body.classList.contains('light-mode');
            localStorage.setItem('pilla_tema', modoClaro ? 'light' : 'dark');
        });
    }

    // Calcular altura das barras do gráfico no Dashboard
    const itens = document.querySelectorAll('.barra-item');
    if (itens.length > 0) {
        let maior = 1;
        itens.forEach(function (item) {
            const bruto = parseFloat(item.dataset.bruto) || 0;
            if (bruto > maior) {
                maior = bruto;
            }
        });

        itens.forEach(function (item) {
            const bruto = parseFloat(item.dataset.bruto) || 0;
            const comb = parseFloat(item.dataset.comb) || 0;
            const colBruto = item.querySelector('.col-bruto');
            const colComb = item.querySelector('.col-comb');

            if (colBruto) {
                colBruto.style.height = Math.round((bruto / maior) * 120) + 'px';
            }
            if (colComb) {
                colComb.style.height = Math.round((comb / maior) * 120) + 'px';
            }
        });
    }
});
