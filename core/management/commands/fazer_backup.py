import os
import glob
import subprocess
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = 'Gera backup compactado do PostgreSQL com retenção diária e mensal (anos)'

    def handle(self, *args, **options):
        db = settings.DATABASES['default']
        pasta_backups = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(pasta_backups, exist_ok=True)

        hoje = datetime.now()
        # Se for dia 1 do mês, marca como 'mensal' para guardar por anos
        tipo = 'mensal' if hoje.day == 1 else 'diario'
        data_str = hoje.strftime('%Y%m%d_%H%M')
        arquivo_saida = os.path.join(pasta_backups, f"pilla_{tipo}_{data_str}.dump")

        pg_dump_cmd = 'pg_dump'
        if os.name == 'nt':
            caminhos_win = sorted(glob.glob(r'C:\Program Files\PostgreSQL\*\bin\pg_dump.exe'), reverse=True)
            if caminhos_win:
                pg_dump_cmd = caminhos_win[0]

        env = os.environ.copy()
        env['PGPASSWORD'] = str(db['PASSWORD'])

        # -Z 9 aplica compressão máxima (um banco de 100MB cai para ~8MB)
        comando = [
            pg_dump_cmd,
            '-h', str(db['HOST']),
            '-p', str(db['PORT']),
            '-U', str(db['USER']),
            '-F', 'c',
            '-Z', '9',
            '-b',
            '-f', arquivo_saida,
            str(db['NAME']),
        ]

        try:
            subprocess.run(comando, env=env, check=True)
            self.stdout.write(self.style.SUCCESS(f'Backup ({tipo}) gerado: {arquivo_saida}'))
            self.limpar_diarios_antigos(pasta_backups, dias=30)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Erro ao gerar backup: {e}'))

    def limpar_diarios_antigos(self, pasta, dias=30):
        """Apaga apenas os backups 'diario' com mais de 30 dias; os 'mensal' ficam guardados por anos."""
        limite = datetime.now() - timedelta(days=dias)
        for nome in os.listdir(pasta):
            if nome.startswith('pilla_diario_'):
                caminho = os.path.join(pasta, nome)
                criado_em = datetime.fromtimestamp(os.path.getmtime(caminho))
                if criado_em < limite:
                    os.remove(caminho)
