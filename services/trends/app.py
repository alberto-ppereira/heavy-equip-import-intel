"""Serviço HTTP mínimo para o n8n disparar a atualização do Google Trends.

Endpoints (rede interna do Docker, sem porta exposta no Windows):
  GET  /saude      -> {"status": "ok"}
  POST /atualizar  -> coleta com pytrends-modern (trends_pytrends.py) e carrega
                      no BigQuery (trends_csv.py); responde 200 com as contagens,
                      503 se o Google bloquear a coleta, 500 em outros erros.

Reaproveita os scripts do repositório, montado no contêiner no mesmo caminho
do WSL (PROJETO_DIR), para que o .env e a chave funcionem sem mudanças.
"""
import json
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

PROJETO = os.environ.get("PROJETO_DIR", "/mnt/c/DATA/c0d3/heavy-equip-import-intel")
INGESTION = os.path.join(PROJETO, "ingestion")
sys.path.insert(0, INGESTION)
os.chdir(INGESTION)

trava = Lock()  # uma atualização por vez


def atualizar():
    import trends_pytrends
    import trends_csv
    from bq import log_run, new_run_id
    try:
        trends_pytrends.main()
    except SystemExit:
        log_run(new_run_id(), "trends_pytrends", "mensal", 0, "error",
                "Coleta bloqueada pelo Google (429); use a exportação manual")
        return 503, {"status": "blocked", "detalhe": "Google bloqueou a coleta; tentar mais tarde ou exportar manualmente"}
    n_tempo, n_uf = trends_csv.main()
    return 200, {"status": "success", "linhas_tempo": n_tempo, "linhas_uf": n_uf}


class Handler(BaseHTTPRequestHandler):
    def _responder(self, codigo, corpo):
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path == "/saude":
            return self._responder(200, {"status": "ok"})
        self._responder(404, {"status": "not_found"})

    def do_POST(self):
        if self.path != "/atualizar":
            return self._responder(404, {"status": "not_found"})
        if not trava.acquire(blocking=False):
            return self._responder(409, {"status": "busy"})
        try:
            codigo, corpo = atualizar()
        except Exception as exc:
            traceback.print_exc()
            codigo, corpo = 500, {"status": "error", "detalhe": repr(exc)[:500]}
        finally:
            trava.release()
        self._responder(codigo, corpo)


if __name__ == "__main__":
    print("[trends-service] ouvindo na porta 8000")
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
