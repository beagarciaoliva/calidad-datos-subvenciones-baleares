"""Reglas de calidad del dato para el fichero de concesiones de subvenciones.

Cada regla devuelve una máscara booleana (True = el registro incumple la regla)
y tiene una severidad: ERROR (se rechaza) o AVISO (pasa, pero se marca).
"""
import re

import pandas as pd

LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"
PATRON_NIF = r"^([A-Z]\d{7}[A-Z0-9]|\d{8}[A-Z]|[XYZ]\d{7}[A-Z])$"


def preparar_tipos(df):
    """Añade las columnas importe_num (número) y fecha (tipo fecha)."""
    d = df.copy()
    d["importe_num"] = pd.to_numeric(
        d["Importe"]
        .str.replace("€", "", regex=False)
        .str.strip()
        .str.replace(".", "", regex=False)
        .str.replace(",", ".", regex=False),
        errors="coerce",
    )
    d["fecha"] = pd.to_datetime(d["Fecha de concesión"], format="%d/%m/%Y", errors="coerce")
    return d


def control_nif_ok(n):
    """True si el dígito o la letra de control es correcto.

    También devuelve True si el formato no es reconocible: de eso se encarga
    la regla nif_formato_invalido.
    """
    if not isinstance(n, str):
        return True
    if re.match(r"^\d{8}[A-Z]$", n):  # DNI
        return LETRAS_DNI[int(n[:8]) % 23] == n[8]
    if re.match(r"^[XYZ]\d{7}[A-Z]$", n):  # NIE
        return LETRAS_DNI[int(str("XYZ".index(n[0])) + n[1:8]) % 23] == n[8]
    if re.match(r"^[A-HJNPQRSUVW]\d{7}[A-Z0-9]$", n):  # CIF
        s = 0
        for i, c in enumerate(n[1:8]):
            x = int(c)
            if i % 2 == 0:
                x = x * 2
                x = x // 10 + x % 10
            s += x
        cd = (10 - s % 10) % 10
        return n[8] in (str(cd), "JABCDEFGHI"[cd])
    return True


def nif_relleno(n):
    """True si los dígitos son todos iguales (00000000) o una secuencia típica (12345678)."""
    if not isinstance(n, str):
        return False
    d = re.sub(r"\D", "", n)
    return len(d) >= 7 and (len(set(d)) == 1 or d in ("1234567", "12345678"))


def aplicar_reglas(d):
    """Aplica todas las reglas. Devuelve (resultados, severidad).

    resultados: DataFrame de booleanos, una columna por regla.
    severidad: Series con "ERROR" o "AVISO" para cada regla.
    """
    nif = d["CIF/NIF beneficiario"]
    enmascarado = nif.str.contains("*", regex=False)
    formato_ok = nif.str.match(PATRON_NIF)
    nombres_por_nif = d[~enmascarado].groupby("CIF/NIF beneficiario")["Nombre beneficiario"].nunique()
    nif_multi = nombres_por_nif[nombres_por_nif > 1].index

    reglas = {
        "fila_duplicada": ("ERROR", d.duplicated()),
        "codigo_concesion_duplicado": ("ERROR", d["Código de concesión"].duplicated()),
        "importe_no_valido": ("ERROR", d["importe_num"].isna() | (d["importe_num"] <= 0)),
        "fecha_invalida_o_fuera_de_2025": ("ERROR", d["fecha"].isna() | (d["fecha"].dt.year != 2025)),
        "nif_formato_invalido": ("ERROR", ~enmascarado & ~formato_ok),
        "nif_digito_control_invalido": ("ERROR", ~enmascarado & formato_ok & ~nif.map(control_nif_ok)),
        "nif_valor_de_relleno": ("ERROR", ~enmascarado & nif.map(nif_relleno)),
        "nif_enmascarado": ("AVISO", enmascarado),
        "nif_con_varios_nombres": ("AVISO", ~enmascarado & nif.isin(nif_multi)),
        "importe_menor_1_euro": ("AVISO", d["importe_num"] < 1),
        "importe_atipico_mayor_100k": ("AVISO", d["importe_num"] > 100000),
        "texto_truncado": (
            "AVISO",
            (d["Convocatoria"].str.len() == 255) | (d["Bases reguladoras"].str.len() == 500),
        ),
        "bases_sin_enlace": ("AVISO", ~d["Bases reguladoras"].str.startswith("http")),
        "espacios_sobrantes_texto": (
            "AVISO",
            d["Convocatoria"].str.contains(r"\s{2,}|^\s|\s$")
            | d["Nombre beneficiario"].str.contains(r"\s{2,}|^\s|\s$"),
        ),
        "garantia_no_sumable": ("AVISO", d["Instrumento"].str.startswith("GARANT")),
    }
    resultados = pd.DataFrame({n: m for n, (s, m) in reglas.items()})
    severidad = pd.Series({n: s for n, (s, m) in reglas.items()})
    return resultados, severidad
