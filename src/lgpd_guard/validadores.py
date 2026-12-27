"""Validadores matemáticos: separam um CPF de verdade de qualquer número com 11 dígitos."""

from __future__ import annotations

import ipaddress
import re
from datetime import date


def digitos(texto: str | None) -> str:
    if not isinstance(texto, str):  # None vira "" e os validadores devolvem False
        return ""
    return re.sub(r"\D", "", texto, flags=re.ASCII)  # só 0-9: dígitos árabes/devanágari não são CPF


def cpf_valido(texto: str) -> bool:
    d = digitos(texto)
    if len(d) != 11 or d == d[0] * 11:  # 111.111.111-11 passa no cálculo, mas não é emitido
        return False
    for tamanho in (9, 10):
        soma = sum(int(d[i]) * (tamanho + 1 - i) for i in range(tamanho))
        verificador = (soma * 10) % 11 % 10
        if verificador != int(d[tamanho]):
            return False
    return True


def pis_valido(texto: str) -> bool:
    """PIS/PASEP/NIS/NIT: 11 dígitos, o último confere com os pesos 3,2,9,8,7,6,5,4,3,2."""
    d = digitos(texto)
    if len(d) != 11 or d == d[0] * 11:
        return False
    soma = sum(int(x) * p for x, p in zip(d[:10], (3, 2, 9, 8, 7, 6, 5, 4, 3, 2), strict=True))
    resto = 11 - soma % 11
    return int(d[10]) == (0 if resto >= 10 else resto)


def cnh_valida(texto: str) -> bool:
    """CNH: 11 dígitos; os dois últimos saem de somas ponderadas (9..1 e 1..9) dos nove primeiros."""
    d = digitos(texto)
    if len(d) != 11 or d == d[0] * 11:
        return False
    n = [int(x) for x in d]
    desconto = 0
    dv1 = sum(n[i] * (9 - i) for i in range(9)) % 11
    if dv1 >= 10:
        dv1, desconto = 0, 2
    dv2 = (sum(n[i] * (1 + i) for i in range(9)) % 11 - desconto) % 11
    if dv2 >= 10:
        dv2 = 0
    return (dv1, dv2) == (n[9], n[10])


def renavam_valido(texto: str) -> bool:
    """RENAVAM: 11 dígitos (o antigo de 9 ganha dois zeros à esquerda); o último sai da soma dos dez primeiros
    com pesos 3,2,9,8,7,6,5,4,3,2 (x10 mod 11)."""
    d = digitos(texto)
    if len(d) == 9:
        d = "00" + d
    if len(d) != 11 or d == d[0] * 11:
        return False
    soma = sum(int(x) * p for x, p in zip(d[:10], (3, 2, 9, 8, 7, 6, 5, 4, 3, 2), strict=True))
    dv = soma * 10 % 11
    return int(d[10]) == (0 if dv == 10 else dv)


def titulo_valido(texto: str) -> bool:
    """Título de eleitor: 12 dígitos (8 de série, 2 da UF de 01 a 28 e 2 verificadores)."""
    d = digitos(texto)
    if len(d) != 12 or d == d[0] * 12:
        return False
    n = [int(x) for x in d]
    if not 1 <= n[8] * 10 + n[9] <= 28:
        return False
    uf = n[8] * 10 + n[9]
    resto1 = sum(n[i] * (i + 2) for i in range(8)) % 11
    dv1 = 1 if resto1 == 0 and uf in (1, 2) else (0 if resto1 == 10 else resto1)
    resto2 = (n[8] * 7 + n[9] * 8 + dv1 * 9) % 11
    dv2 = 1 if resto2 == 0 and uf in (1, 2) else (0 if resto2 == 10 else resto2)
    return (dv1, dv2) == (n[10], n[11])


def cnpj_valido(texto: str) -> bool:
    """CNPJ numérico ou alfanumérico (a partir de jul/2026): os 12 primeiros caracteres podem ser letras.

    Cada caractere vale `ord(c) - 48` (0 a 9 para os números, 17 a 42 para A a Z); os pesos e os
    dois dígitos verificadores continuam os mesmos do CNPJ antigo.
    """
    if not isinstance(texto, str):
        return False
    d = re.sub(r"[\s.\-/]", "", texto, flags=re.ASCII)
    if not d.isascii():
        return False  # `.upper()` de 'ß' vira 'SS' e mudaria o tamanho do documento
    d = d.upper()
    if not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", d) or d == d[0] * 14:
        return False
    for tamanho, pesos in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]), (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        resto = sum((ord(d[i]) - 48) * pesos[i] for i in range(tamanho)) % 11
        verificador = 0 if resto < 2 else 11 - resto
        if verificador != int(d[tamanho]):
            return False
    return True


def luhn_valido(texto: str) -> bool:
    """Algoritmo de Luhn, usado pelos números de cartão de crédito e débito."""
    d = digitos(texto)
    if not 13 <= len(d) <= 19 or d == d[0] * len(d):
        return False
    total = 0
    for i, c in enumerate(reversed(d)):
        n = int(c)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def ip_valido(texto: str) -> bool:
    """IPv4 com quatro partes de 0 a 255, sem zero à esquerda; rejeita 0.0.0.0 e 255.255.255.255."""
    if not isinstance(texto, str):
        return False
    partes = texto.split(".")
    if len(partes) != 4 or not all(p.isascii() and p.isdigit() and len(p) <= 3 for p in partes):
        return False
    if any(len(p) > 1 and p.startswith("0") for p in partes):
        return False  # 01.02.03.04 parece mais código ou data do que IP
    nums = [int(p) for p in partes]
    return all(n <= 255 for n in nums) and nums not in ([0, 0, 0, 0], [255, 255, 255, 255])


def ip6_valido(texto: str) -> bool:
    """IPv6 válido (completo ou com `::`), fora o `::` vazio e o loopback `::1`."""
    if not isinstance(texto, str) or texto.count(":") < 2:
        return False
    try:
        ip = ipaddress.IPv6Address(texto)
    except ValueError:
        return False
    return not ip.is_unspecified and not ip.is_loopback


def ddd_valido(ddd: str) -> bool:
    """DDDs brasileiros existentes (11 a 99, sem os não atribuídos)."""
    validos = {
        11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28, 31, 32, 33, 34, 35, 37, 38,
        41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68, 69,
        71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92, 93, 94, 95, 96, 97, 98, 99,
    }
    if not isinstance(ddd, str):
        return False
    return ddd.isascii() and ddd.isdigit() and int(ddd) in validos  # "²".isdigit() é True e int() quebraria


def data_valida(texto: str) -> bool:
    """DD/MM/AAAA, DD-MM-AAAA, DD.MM.AAAA ou AAAA-MM-DD que existe no calendário (rejeita 31/02 e 29/02 de ano comum)."""
    if not isinstance(texto, str):
        return False
    sep = next((c for c in "/-." if c in texto), "/")
    partes = texto.split(sep)
    if len(partes) != 3 or not all(p.isascii() and p.isdigit() for p in partes):
        return False
    d, m, a = (partes[2], partes[1], partes[0]) if len(partes[0]) == 4 else (partes[0], partes[1], partes[2])
    if sep != "/" and len(partes[0]) == 4 and sep != "-":
        return False  # AAAA.MM.DD não é usado; ISO é só com hífen
    try:
        date(int(a), int(m), int(d))
    except ValueError:
        return False
    return True
