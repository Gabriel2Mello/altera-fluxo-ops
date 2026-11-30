"""Registra incidentes localmente para envio por um processo separado."""
from contextlib import closing, suppress
import logging
import os
from pathlib import Path
import sqlite3
import time


def conectar(pasta: Path) -> sqlite3.Connection:
    banco = sqlite3.connect(pasta / 'incidentes.sqlite3', timeout=1)
    try:
        banco.execute("""CREATE TABLE IF NOT EXISTS incidentes (
            codigo TEXT NOT NULL, janela INTEGER NOT NULL, inicio INTEGER NOT NULL,
            quantidade INTEGER NOT NULL DEFAULT 1, estado TEXT NOT NULL DEFAULT 'pendente',
            PRIMARY KEY(codigo, janela))""")
    except BaseException:
        banco.close()
        raise
    return banco


def registrar(codigo: str) -> None:
    try:
        pasta = os.getenv('NUNES_INCIDENTES_DIR')
        if not pasta:
            return
        agora = int(time.time())
        with closing(conectar(Path(pasta))) as banco, banco:
            banco.execute("""INSERT INTO incidentes(codigo, janela, inicio) VALUES(?,?,?)
                ON CONFLICT(codigo, janela) DO UPDATE SET quantidade=quantidade+1""",
                (codigo, agora // 600, agora))
    except Exception as erro:
        # O diagnóstico é opcional, inclusive se o próprio log estiver indisponível.
        with suppress(Exception):
            logger = logging.getLogger(__name__)
            if logger.hasHandlers():
                logger.warning('Fila de incidentes indisponível (%s, %s).',
                               codigo, type(erro).__name__)
