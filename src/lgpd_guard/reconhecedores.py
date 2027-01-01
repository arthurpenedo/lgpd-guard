"""Reconhecedores por regra: padrão + validador matemático + palavras de contexto.

Três níveis de confiança, do mais forte ao mais fraco:
- regra+validador: o formato bate E os dígitos verificadores conferem (CPF, CNPJ, cartão);
- regra: formato inequívoco por si só (e-mail, UUID de chave Pix, placa);
- regra+contexto: formato ambíguo, aceito só com uma palavra-chave por perto (RG, conta, nascimento).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace

from . import validadores as v
from .entidades import Entidade

# separador opcional entre blocos de dígitos: ponto, hífen, espaço ou barra
_S = r"[\s.\-/]?"


def _sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


@dataclass(frozen=True)
class Reconhecedor:
    tipo: str
    padrao: re.Pattern
    validador: Callable[[str], bool] | None = None
    contexto: re.Pattern | None = None  # palavras que precisam aparecer perto
    contexto_obrigatorio: bool = False
    janela: int = 40
    confianca: float = 0.95
    grupo: int = 0

    def encontrar(self, texto: str, texto_norm: str) -> Iterator[Entidade]:
        for achado in self.padrao.finditer(texto):
            inicio, fim = achado.span(self.grupo)
            trecho = texto[inicio:fim]
            if self.validador and not self.validador(trecho):
                continue
            perto = texto_norm[max(0, inicio - self.janela):inicio]
            tem_contexto = bool(self.contexto and self.contexto.search(perto))
            if self.contexto_obrigatorio and not tem_contexto:
                continue
            fonte = "regra+validador" if self.validador else ("regra+contexto" if tem_contexto else "regra")
            confianca = min(1.0, self.confianca + (0.05 if tem_contexto else 0))
            yield Entidade(inicio, fim, self.tipo, trecho, round(confianca, 2), fonte)


def _telefone_valido(trecho: str) -> bool:
    d = v.digitos(trecho)
    if d.startswith("55") and len(d) in (12, 13):
        d = d[2:]
    if len(d) in (10, 11):
        if not v.ddd_valido(d[:2]):
            return False
        if len(d) == 11 and d[2] != "9":  # celular com 9 dígitos começa com 9
            return False
        if "+" in trecho or "(" in trecho:  # +55 ou (DDD): é telefone, mesmo que os dígitos formem um CPF
            return True
        return not v.cpf_valido(d)  # 11 dígitos soltos que são um CPF válido ficam com o CPF
    return len(d) in (8, 9) and not trecho.strip().isdigit()  # sem DDD, só com separador (9999-9999)


def _cartao_valido(trecho: str) -> bool:
    # 15 (Amex), 16 (Visa, Master, Elo) ou 19 dígitos: impede que um telefone com +55
    # (13 dígitos) que passe no Luhn por acaso vire cartão
    return len(v.digitos(trecho)) in (15, 16, 19) and v.luhn_valido(trecho)


_CONTEXTO_TELEFONE = re.compile(r"tel|fone|celular|whats|zap|contato|ligar|ligue|\bliga\b|numero|\bpix\b")

RECONHECEDORES: list[Reconhecedor] = [
    Reconhecedor("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), confianca=0.99),
    Reconhecedor("PIX_ALEATORIA", re.compile(
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"), confianca=0.95),
    Reconhecedor("CNPJ", re.compile(rf"(?<![\d.])\d{{2}}{_S}\d{{3}}{_S}\d{{3}}{_S}\d{{4}}{_S}\d{{2}}(?![\d])"),
                 validador=v.cnpj_valido, confianca=0.97),
    # CNPJ alfanumérico (a partir de jul/2026): letras maiúsculas nos 12 primeiros caracteres, só com validador
    Reconhecedor("CNPJ", re.compile(
        rf"(?<![0-9A-Za-z.])(?=[0-9.\-/]*[A-Z])[0-9A-Z]{{2}}{_S}[0-9A-Z]{{3}}{_S}[0-9A-Z]{{3}}{_S}[0-9A-Z]{{4}}{_S}\d{{2}}(?![0-9A-Za-z])"),
                 validador=v.cnpj_valido, confianca=0.97),
    Reconhecedor("CPF", re.compile(rf"(?<![\d.])\d{{3}}{_S}\d{{3}}{_S}\d{{3}}{_S}\d{{2}}(?![\d])"),
                 validador=v.cpf_valido, contexto=re.compile(r"\bcpf\b"), confianca=0.95),
    Reconhecedor("CARTAO", re.compile(r"(?<![\d+])(?:\d[ \-.]?){12,18}\d(?!\d)"),
                 validador=_cartao_valido, contexto=re.compile(r"cartao|credito|debito|visa|master|elo\b"),
                 confianca=0.9),
    # telefone formatado: parênteses, hífen, espaço ou +55 deixam claro que é telefone
    Reconhecedor("TELEFONE", re.compile(
        r"(?<![\d\w])(?:\+?55[\s.-]?)?(?:\(?\d{2}\)?[\s.-]?)?9?\d{4}[\s.-]?\d{4}(?![\d\w])"),
        validador=lambda s: _telefone_valido(s) and not s.isdigit(), contexto=_CONTEXTO_TELEFONE, confianca=0.85),
    # só dígitos: pode ser protocolo ou número de pedido, então exige contexto ("me liga no", "celular"...)
    Reconhecedor("TELEFONE", re.compile(r"(?<![\d\w])(?:55)?\d{10,11}(?![\d\w])"),
                 validador=_telefone_valido, contexto=_CONTEXTO_TELEFONE, contexto_obrigatorio=True, confianca=0.8),
    Reconhecedor("CEP", re.compile(r"(?<![\d.])\d{5}-\d{3}(?!\d)"),
                 contexto=re.compile(r"\bcep\b|endereco|rua|av\b|avenida"), confianca=0.85),
    Reconhecedor("CEP", re.compile(r"(?<![\d.])\d{8}(?!\d)"), contexto=re.compile(r"\bcep\b"),
                 contexto_obrigatorio=True, janela=15, confianca=0.85),
    # IP identifica o titular pelo Marco Civil/LGPD; versões ("1.2.3.4") confundem, então só com contexto
    Reconhecedor("IP", re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d]|\.\d)"), validador=v.ip_valido,
                 contexto=re.compile(r"\bip\b|endereco ip|acessou|conectou|conexao|host|origem|login"),
                 contexto_obrigatorio=True, janela=30, confianca=0.85),
    Reconhecedor("IP", re.compile(r"(?<![\w:.])[0-9A-Fa-f:]{3,39}(?![\w:])"), validador=v.ip6_valido,
                 contexto=re.compile(r"\bip\b|endereco ip|ipv6|acessou|conectou|conexao|host|origem|login"),
                 contexto_obrigatorio=True, janela=30, confianca=0.85),
    Reconhecedor("PLACA", re.compile(r"\b[A-Z]{3}-?\d[A-Z0-9]\d{2}\b"), confianca=0.85),
    Reconhecedor("RG", re.compile(r"(?<![\d.])\d{1,2}\.?\d{3}\.?\d{3}-?[\dxX](?![\d])"),
                 contexto=re.compile(r"\brg\b|identidade|registro geral"), contexto_obrigatorio=True, confianca=0.85),
    Reconhecedor("PIS", re.compile(r"(?<![\d.])\d{3}\.?\d{5}\.?\d{2}-?\d(?![\d])"), validador=v.pis_valido,
                 contexto=re.compile(r"\bpis\b|\bnis\b|\bnit\b|pasep"), contexto_obrigatorio=True, confianca=0.9),
    Reconhecedor("CNH", re.compile(r"(?<![\d.])\d{11}(?![\d])"), validador=v.cnh_valida,
                 contexto=re.compile(r"\bcnh\b|habilitacao|carteira de motorista"), contexto_obrigatorio=True,
                 confianca=0.9),
    Reconhecedor("RENAVAM", re.compile(r"(?<![\d.])(?:\d{11}|\d{9})(?![\d])"), validador=v.renavam_valido,
                 contexto=re.compile(r"renavam|crlv|documento do veiculo|registro do veiculo"),
                 contexto_obrigatorio=True, janela=30, confianca=0.9),
    Reconhecedor("TITULO_ELEITOR", re.compile(r"(?<![\d.])\d{4}\s?\d{4}\s?\d{4}(?![\d])"), validador=v.titulo_valido,
                 contexto=re.compile(r"titulo (?:de )?eleitor|titulo eleitoral|\beleitor\b|zona eleitoral"),
                 contexto_obrigatorio=True, janela=40, confianca=0.9),
    Reconhecedor("PASSAPORTE", re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}\d{6}(?![A-Za-z0-9])"),
                 contexto=re.compile(r"passaporte|passport"), contexto_obrigatorio=True, janela=30, confianca=0.85),
    Reconhecedor("CONTA_BANCARIA", re.compile(
        r"(?:ag(?:encia|\.)?\s*:?\s*)?(\d{4}(?:-\d)?\s*(?:/|,|e)?\s*(?:c/?c|conta(?: corrente)?)?\s*:?\s*\d{4,12}-[\dxX])",
        re.IGNORECASE), contexto=re.compile(r"agencia|\bag\b|conta|\bc/?c\b|deposit|transfer"),
        contexto_obrigatorio=True, janela=50, confianca=0.85, grupo=1),
    Reconhecedor("DATA_NASCIMENTO", re.compile(r"\b(?:\d{2}([/.-])\d{2}\1(?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2})\b"),
                 validador=v.data_valida,
                 contexto=re.compile(r"nasc|nasceu|aniversario|idade|\bborn\b|birth|\bdob\b"), contexto_obrigatorio=True,
                 janela=45, confianca=0.85),
    Reconhecedor("ENDERECO", re.compile(
        r"\b(?:Rua|R\.|Avenida|Av\.?|Travessa|Alameda|Al\.|Rodovia|Estrada|Praça|Largo)\s+(?:d[aeo]s?\s+)?"
        r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ÿ'.]*(?:\s+(?:d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][\wÀ-ÿ'.]*){0,5}"
        r",?\s*(?:n[º°o.]?\s*)?\d{1,5}(?:\s*[-,]\s*(?:apto?\.?|apartamento|bloco|casa|sala)\s*\w+)?"),
        confianca=0.85),
]


def reconhecer(texto: str) -> list[Entidade]:
    """Aplica todos os reconhecedores por regra (sem resolver sobreposições)."""
    if not isinstance(texto, str):  # None (campo vazio de CSV/JSON) não tem dado pessoal para achar
        return []
    if _INVISIVEIS.search(texto):  # caractere invisível no meio do número não pode esconder o dado
        return _reconhecer_sem_invisiveis(texto)
    if _LARGURA_TOTAL.search(texto) or _tem_digito_de_outro_alfabeto(texto):  # "１２３" e "١٢٣" não podem esconder o dado
        return _reconhecer_largura_total(texto)
    norm = _sem_acento(texto)
    return [e for r in RECONHECEDORES for e in r.encontrar(texto, norm)]


_LARGURA_TOTAL = re.compile("[\uff01-\uff5e]")
_PARA_ASCII = {c: c - 0xFEE0 for c in range(0xFF01, 0xFF5F)}  # mesma posição, só troca o caractere


def _tem_digito_de_outro_alfabeto(texto: str) -> bool:
    """Dígito árabe-índico, devanágari etc.: `\\d` do Python casa, mas os validadores esperam ASCII."""
    return any(c.isdecimal() and not c.isascii() for c in texto)


def _para_ascii(texto: str) -> str:
    """Mesmo tamanho: largura total vira ASCII e todo dígito decimal vira 0-9."""
    texto = texto.translate(_PARA_ASCII)
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() and not c.isascii() else c for c in texto)


def _reconhecer_largura_total(texto: str) -> list[Entidade]:
    """Acha as entidades no texto em ASCII (mesmo tamanho) e devolve o trecho original."""
    ascii_ = _para_ascii(texto)
    achadas = [e for r in RECONHECEDORES for e in r.encontrar(ascii_, _sem_acento(ascii_))]
    return [replace(e, texto=texto[e.inicio : e.fim]) for e in achadas]


_INVISIVEIS = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")


def _reconhecer_sem_invisiveis(texto: str) -> list[Entidade]:
    """Acha as entidades no texto sem os invisíveis e devolve as posições do texto original."""
    posicoes = [i for i, c in enumerate(texto) if not _INVISIVEIS.match(c)]
    limpo = "".join(texto[i] for i in posicoes)
    norm = _sem_acento(limpo)
    achadas = [e for r in RECONHECEDORES for e in r.encontrar(limpo, norm)]
    saida = []
    for e in achadas:
        ini, fim = posicoes[e.inicio], posicoes[e.fim - 1] + 1
        saida.append(replace(e, inicio=ini, fim=fim, texto=texto[ini:fim]))
    return saida
