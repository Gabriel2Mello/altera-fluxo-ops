"""Identifica a revisão de um build sem depender de Git na instalação."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def tag_de_versao(valor: object) -> bool:
    if not isinstance(valor, str) or not valor.startswith('v'):
        return False
    partes = valor[1:].split('.')
    return len(partes) == 3 and all(
        parte.isascii() and parte.isdecimal() and (parte == '0' or not parte.startswith('0'))
        for parte in partes
    )


def selecionar_tag(tags: str) -> str | None:
    versoes = [tag for tag in tags.splitlines() if tag_de_versao(tag)]
    if len(versoes) > 1:
        raise ValueError('Mais de uma tag de versão aponta para o mesmo commit.')
    return versoes[0] if versoes else None


def identificar(raiz: Path) -> dict[str, str | bool | int | None]:
    raiz = raiz.resolve()
    metadados: dict[str, str | bool | int | None] = {
        'formato': 1, 'versao': None, 'commit': None, 'checkout_modificado': None,
    }
    if not (raiz / '.git').exists():
        return metadados

    def git(*args: str) -> str:
        return subprocess.check_output(
            ['git', '--no-optional-locks', '-c', f'safe.directory={raiz.as_posix()}',
             '-c', 'core.fsmonitor=false', '-C', str(raiz), *args],
            env=os.environ.copy(),
            timeout=15, encoding='utf-8', errors='surrogateescape',
        ).strip()

    commit = git('rev-parse', '--verify', 'HEAD')
    if len(commit) != 40 or any(letra not in '0123456789abcdef' for letra in commit):
        raise ValueError('Commit de origem inválido.')
    modificado = bool(git('status', '--porcelain=v1', '--untracked-files=all'))
    metadados.update(commit=commit, checkout_modificado=modificado)
    if not modificado:
        metadados['versao'] = selecionar_tag(git('tag', '--points-at', commit, '--list', 'v*'))
    return metadados


def confirmar(raiz: Path, inicial: dict[str, str | bool | int | None]) -> None:
    if identificar(raiz) != inicial:
        raise ValueError('A identificação do checkout mudou durante a compilação.')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destino', type=Path, help='caminho novo do manifesto JSON')
    parser.add_argument('--conferir', action='store_true', help='comparar com os metadados lidos de stdin')
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parent
    try:
        metadados = identificar(raiz)
        if args.conferir and metadados != json.load(sys.stdin):
            raise ValueError('A identificação do checkout mudou durante a compilação.')
        if args.destino:
            with args.destino.open('x', encoding='utf-8') as arquivo:
                json.dump(metadados, arquivo, indent=2)
                arquivo.write('\n')
        else:
            print(json.dumps(metadados))
    except (OSError, ValueError, subprocess.SubprocessError) as erro:
        parser.exit(1, f'{erro}\n')


if __name__ == '__main__':
    main()
