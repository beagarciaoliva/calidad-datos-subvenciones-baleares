"""Tests de las reglas de calidad con datos sintéticos (no hay datos personales reales)."""
import pandas as pd
import pytest

from calidad.reglas import aplicar_reglas, control_nif_ok, nif_relleno, preparar_tipos


def registro(**cambios):
    """Un registro válido de partida; se sobreescriben solo los campos que interesan."""
    base = {
        "Departamento": "CONSELLERIA DE PRUEBA",
        "Convocatoria": "Ayudas de prueba",
        "Bases reguladoras": "https://www.caib.es/ejemplo",
        "Código de concesión": "SB000000001",
        "Fecha de concesión": "15/03/2025",
        "CIF/NIF beneficiario": "B12345674",
        "Nombre beneficiario": "EMPRESA DE PRUEBA SL",
        "Importe": "1.000,00 €",
        "Instrumento": "SUBVENCIÓN y ENTREGA DINERARIA SIN CONTRAPRESTACIÓN",
    }
    base.update(cambios)
    return base


def evaluar(filas):
    df = preparar_tipos(pd.DataFrame(filas))
    return aplicar_reglas(df)


def test_registro_valido_no_tiene_errores():
    resultados, severidad = evaluar([registro()])
    errores = severidad[severidad == "ERROR"].index
    assert not resultados[errores].any(axis=None)


@pytest.mark.parametrize("nif, esperado", [
    ("00000000T", True),
    ("00000000A", False),
    ("B12345674", True),
    ("B12345675", False),
    ("12345678Z", True),
    ("12345678A", False),
])
def test_control_nif(nif, esperado):
    assert control_nif_ok(nif) is esperado


@pytest.mark.parametrize("nif, esperado", [
    ("00000000T", True),
    ("11111111H", True),
    ("12345678Z", True),
    ("B76543210", False),
])
def test_nif_relleno(nif, esperado):
    assert nif_relleno(nif) is esperado


def test_importe_negativo_es_error():
    resultados, _ = evaluar([registro(Importe="-100,00 €")])
    assert resultados["importe_no_valido"].iloc[0]


def test_fecha_fuera_de_2025_es_error():
    resultados, _ = evaluar([registro(**{"Fecha de concesión": "01/05/2019"})])
    assert resultados["fecha_invalida_o_fuera_de_2025"].iloc[0]


def test_nif_formato_invalido_es_error():
    resultados, severidad = evaluar([registro(**{"CIF/NIF beneficiario": "ZZ001"})])
    assert resultados["nif_formato_invalido"].iloc[0]
    assert severidad["nif_formato_invalido"] == "ERROR"


def test_nif_extranjero_con_guiones_se_rechaza():
    resultados, _ = evaluar([registro(**{"CIF/NIF beneficiario": "99-99999999-9"})])
    assert resultados["nif_formato_invalido"].iloc[0]


def test_nif_enmascarado_es_aviso_y_no_error():
    resultados, severidad = evaluar([registro(**{"CIF/NIF beneficiario": "***1234**"})])
    assert resultados["nif_enmascarado"].iloc[0]
    assert severidad["nif_enmascarado"] == "AVISO"
    assert not resultados["nif_formato_invalido"].iloc[0]


def test_duplicados_se_detectan():
    fila = registro()
    resultados, _ = evaluar([fila, fila])
    assert resultados["fila_duplicada"].sum() == 1
    assert resultados["codigo_concesion_duplicado"].sum() == 1


def test_garantia_es_aviso():
    resultados, severidad = evaluar([registro(Instrumento="GARANTÍA")])
    assert resultados["garantia_no_sumable"].iloc[0]
    assert severidad["garantia_no_sumable"] == "AVISO"


def test_importe_atipico_es_aviso():
    resultados, _ = evaluar([registro(Importe="250.000,00 €")])
    assert resultados["importe_atipico_mayor_100k"].iloc[0]
