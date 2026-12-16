# Calidad y gobierno del dato en subvenciones públicas

![Tests](https://github.com/beagarciaoliva/calidad-datos-subvenciones-baleares/actions/workflows/tests.yml/badge.svg)

Pipeline en Python para evaluar y mejorar la calidad de un dataset público real: las concesiones de subvenciones de la Comunidad Autónoma de las Illes Balears en 2025.

El proyecto reproduce a pequeña escala un ciclo de gobierno del dato: identificar anomalías, definir reglas de negocio con severidad, separar los registros fiables de las incidencias, proteger los datos personales y documentar cada decisión.

## Qué demuestra este proyecto

- Un flujo completo de calidad del dato con código abierto (Python y pandas), como alternativa a herramientas comerciales de calidad e integración.
- Reglas de calidad documentadas, cada una con su severidad (ERROR / AVISO) y su motivo de negocio.
- Validación de las reglas con errores sintéticos inyectados en una copia.
- Código modular (`src/calidad`) con tests automáticos que se ejecutan en GitHub Actions.
- Tratamiento de datos personales (GDPR): seudonimización reversible y anonimización con comprobación de k-anonimato.

## Datos

| Aspecto | Detalle |
|---|---|
| Fuente | [Portal de Transparencia del Govern de les Illes Balears, Concesiones de subvenciones](https://www.caib.es/sites/transparencia/es/concesiones_de_subvenciones/) (datos extraídos de la BDNS) |
| Fichero | `subvenciones_concesiones_2025-ES.csv` (concesiones de 2025) |
| Fecha de descarga | 11/12/2026 |
| Tamaño y formato | 81.995 registros y 9 columnas; CSV en UTF-8, separador `;` |
| Columnas | Departamento, Convocatoria, Bases reguladoras, Código de concesión, Fecha de concesión, CIF/NIF beneficiario, Nombre beneficiario, Importe, Instrumento |
| Cobertura | Concesiones con fecha entre el 01/01/2025 y el 31/12/2025 |
| Contenido | Personas físicas y jurídicas de 43 departamentos; 81.270 subvenciones y entregas dinerarias y 725 garantías |

**Los datos no se incluyen en este repositorio** porque contienen nombres de personas físicas. Hay que descargarlos de la fuente original (ver "Cómo ejecutarlo"). Los resultados publicados en el cuaderno no muestran nombres ni NIF.

**Trazabilidad de la fuente:** la BDNS retira las concesiones pasados cuatro años desde su concesión, y las de personas físicas al año siguiente, por lo que los ficheros publicados cambian con el tiempo. Se registra la fecha de descarga y se trabaja siempre sobre la copia descargada.

## Estructura del repositorio

```
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── .github/workflows/    Tests automáticos (GitHub Actions)
├── src/calidad/          Reglas de calidad (módulo de Python)
├── tests/                Tests con datos sintéticos
└── notebooks/            Cuaderno con todo el análisis
```

La carpeta `data/` se crea en local y está excluida del control de versiones (`.gitignore`).

## Flujo del pipeline

1. **Lectura** del fichero como texto, con la codificación y el separador correctos.
2. **Perfilado**: tipos, nulos, valores distintos, longitudes máximas y duplicados.
3. **Conversión de tipos**: el importe viene como texto con símbolo € y coma decimal, y la fecha en formato dd/mm/aaaa.
4. **Reglas de calidad**: cada regla tiene nombre, severidad y motivo. Se definen en el módulo `src/calidad/reglas.py`, cubierto por tests automáticos.
5. **Segregación**: los registros con algún ERROR van a la tabla de rechazados con su motivo; el resto pasa a la tabla de válidos, con los AVISOS anotados.
6. **Validación de las reglas** con errores sintéticos.
7. **Seudonimización** y **anonimización** de los datos personales.

## Reglas de calidad

- **ERROR**: el registro no es fiable y se rechaza (pasa a la tabla de incidencias para su revisión, no se elimina).
- **AVISO**: el registro pasa, pero queda marcado para revisión.

| Regla | Severidad | Motivo de negocio | Registros afectados |
|---|---|---|---|
| `fila_duplicada` | ERROR | Un registro repetido infla importes y recuentos. | 0 |
| `codigo_concesion_duplicado` | ERROR | El código identifica cada concesión y debe ser único. | 0 |
| `importe_no_valido` | ERROR | Una concesión sin importe numérico positivo no es interpretable. | 0 |
| `fecha_invalida_o_fuera_de_2025` | ERROR | La fecha debe existir y caer en el año del fichero. | 0 |
| `nif_formato_invalido` | ERROR | El identificador no tiene la estructura de un CIF, NIF o NIE español, por lo que no permite identificar de forma fiable al beneficiario. Se trata como error aunque pueda haber beneficiarios extranjeros: el registro pasa a la tabla de incidencias para que se revise o se corrija en origen. | 8 |
| `nif_digito_control_invalido` | ERROR | El dígito o la letra de control no corresponde al número, lo que indica un identificador falso o mal escrito. | 0 |
| `nif_valor_de_relleno` | ERROR | Dígitos repetidos (00000000) o secuencias (12345678) son valores de relleno, no identificadores. | 0 |
| `nif_enmascarado` | AVISO (sistémico) | El enmascarado en origen impide validar el control y cruzar beneficiarios; es una característica de la fuente. | 62.514 |
| `nif_con_varios_nombres` | AVISO | El mismo NIF completo aparece con nombres distintos: posible error de escritura o de identidad. | 3.737 registros (250 NIF) |
| `importe_menor_1_euro` | AVISO | Importes simbólicos que pueden ser errores de unidad. | 76 |
| `importe_atipico_mayor_100k` | AVISO | Importes muy superiores a la mediana (868 €) requieren revisión; pueden ser legítimos. | 750 |
| `texto_truncado` | AVISO | Convocatoria cortada en 255 caracteres y bases reguladoras en 500, con posible pérdida de información. | 2.011 |
| `bases_sin_enlace` | AVISO | El campo de bases reguladoras contiene texto en lugar de un enlace. | 4.195 |
| `espacios_sobrantes_texto` | AVISO | Textos sin normalizar dificultan cruces y deduplicación. | 41.148 |
| `garantia_no_sumable` | AVISO | Las garantías no son dinero concedido y no deben sumarse a las subvenciones. | 725 |

## Resultados

- Registros leídos: 81.995, sin líneas mal formadas y con 9 columnas.
- Sin nulos en ninguna columna, sin filas duplicadas y con código de concesión único.
- Todas las fechas son válidas y caen en 2025.
- **Rechazados: 8** (todos por `nif_formato_invalido`). **Válidos: 81.987.**
- Válidos con algún aviso: 73.781; 50.339 si se excluye el aviso sistémico `nif_enmascarado`.

### Validación con errores sintéticos

Para comprobar que las reglas detectan lo que deben, se tomó una muestra de 5.000 registros válidos y se inyectaron 69 errores **sintéticos** (creados a propósito, no son datos reales). Después se aplicaron las reglas de ERROR y se comparó lo detectado con lo inyectado.

| Regla | Errores inyectados | Detectados |
|---|---|---|
| `fila_duplicada` | 20 | 20 |
| `codigo_concesion_duplicado` | 20 | 20 |
| `importe_no_valido` | 15 | 15 |
| `fecha_invalida_o_fuera_de_2025` | 10 | 10 |
| `nif_formato_invalido` | 12 | 12 |
| `nif_digito_control_invalido` | 6 | 6 |
| `nif_valor_de_relleno` | 6 | 6 |

Las siete reglas de ERROR detectaron todos los errores inyectados y no rechazaron ningún registro válido (69 rechazados de 5.020). Esta validación comprueba que el código de las reglas funciona; no sustituye la revisión con el negocio de si las reglas son las adecuadas.

## Protección de datos personales

**Seudonimización (reversible).** El NIF y el nombre del beneficiario se sustituyen por un identificador (`beneficiario_id`) calculado con HMAC-SHA256 y una clave secreta que se solicita al ejecutar y no se escribe en el cuaderno. El mismo beneficiario recibe siempre el mismo identificador, lo que permite analizar sin ver quién es. La tabla de equivalencias (identificador, NIF, nombre) permite reidentificar, por lo que debe guardarse aparte con acceso restringido y **no se publica**. Resultado: 28.647 beneficiarios distintos.

**Anonimización (irreversible).** Se eliminan nombre, NIF y código de concesión, la fecha se generaliza a mes y el importe a cinco tramos. Se comprueba el k-anonimato (k = 5) sobre las combinaciones de departamento, instrumento, tramo de importe y mes: hay 766 grupos y 539 registros (0,66 %) en grupos de menos de 5 que se suprimen, de modo que la versión final tiene 81.448 registros.

## Hallazgos

- **Estructura limpia:** el fichero no tiene líneas mal formadas, nulos ni duplicados, y el código de concesión es único.
- **NIF enmascarado en el 76,2 %** (62.514 registros), con dos patrones principales y 10 variantes minoritarias.
- **Privacidad:** con el NIF enmascarado, el nombre del beneficiario sigue completo, así que el enmascarado parcial no anonimiza el registro.
- **Identificadores inválidos:** 8 NIF completos, de 19.481, no tienen formato reconocible, y cuatro de ellos pertenecen a ayudas a comunidades baleares en el exterior. Los 19.473 restantes superan la validación del dígito o letra de control y no hay valores de relleno. No aparece ningún DNI de persona física completo: todos vienen enmascarados.
- **Inconsistencias de identidad:** 250 NIF (de 5.160 completos distintos) aparecen con más de un nombre, y 16 nombres con más de un NIF.
- **Importes:** se guardan como texto; la mediana es 868 € y el máximo 20 millones; 750 superan los 100.000 € y 76 son menores de 1 €.
- **Textos truncados** en Convocatoria (255 caracteres) y Bases reguladoras (500).
- **Dos instrumentos:** 725 garantías conviven con 81.270 subvenciones y no deben sumarse.
- **Concentración:** el Fondo de Garantía Agraria y Pesquera (FOGAIBA) aporta el 62,6 % de los registros.

## Decisiones de gobierno del dato

- **ERROR frente a AVISO:** solo se rechaza lo que impide confiar en el registro para identificar al beneficiario o interpretar la concesión. La pregunta que se aplica a cada regla es: ¿puedo seguir confiando en este registro para identificar al beneficiario o interpretar la concesión? Si la respuesta es no (registro duplicado, importe o fecha imposibles, identificador que no es un CIF, NIF o NIE español válido), la regla es un ERROR. Si el registro es utilizable pero mejorable (textos con espacios, importes atípicos, NIF enmascarado en origen), es un AVISO: se marca y se deja pasar, para no perder información válida. Los ERROR no se eliminan, pasan a la tabla de incidencias para su revisión.
- **NIF inválido como ERROR:** se rechaza todo identificador que no sea un CIF, NIF o NIE español reconocible, con dígito o letra de control correctos y sin valores de relleno. Los rechazados no se eliminan: pasan a la tabla de incidencias para su revisión.
- **Avisos sistémicos:** un aviso que afecta a una parte muy grande del fichero por cómo está construida la fuente (el NIF enmascarado, 76 %) se trata como característica de la fuente, no como incidencia de cada registro, y se informa por separado.
- **Enmascarado parcial no es anonimización:** el NIF oculto con el nombre visible sigue siendo dato personal.

## Limitaciones

- Solo se valida un fichero anual (2025) de una comunidad autónoma.
- El dígito o la letra de control del NIF solo se puede validar en los 19.481 registros con NIF completo, y la regla solo reconoce identificadores españoles (CIF, NIF, NIE).
- Algunos umbrales, como los 100.000 €, son orientativos y deberían validarse con el negocio.
- Con 0 errores en las reglas básicas, la demostración de detección se apoya en datos sintéticos, que se identifican como tales.
- La comprobación de k-anonimato solo cubre los cuasi-identificadores elegidos: no es una garantía formal de anonimato.

## Cómo ejecutarlo

Requisitos: Python 3, Git y, para abrir el cuaderno, Visual Studio Code con las extensiones Python y Jupyter.

```bash
git clone https://github.com/beagarciaoliva/calidad-datos-subvenciones-baleares.git
cd calidad-datos-subvenciones-baleares
python -m venv .venv
.venv\Scripts\activate        # en Windows (PowerShell)
pip install -r requirements.txt
```

1. Descarga el CSV de concesiones de 2025 desde el [Portal de Transparencia de Baleares](https://www.caib.es/sites/transparencia/es/concesiones_de_subvenciones/) y guárdalo en una carpeta `data/` (no se versiona).
2. Abre el cuaderno de `notebooks/` en VS Code y selecciona el kernel de `.venv`.
3. Comprueba que la ruta del CSV en la celda de lectura coincide con la de tu fichero.
4. Ejecuta todas las celdas. En la celda de seudonimización se pedirá una clave secreta: escribe cualquier frase y guárdala.

Las cifras del README deberían reproducirse con el fichero de 2025 descargado en la fecha indicada; si la fuente ha cambiado, pueden variar ligeramente.

## Tests

Las reglas están cubiertas por tests con registros sintéticos (no usan datos reales). Para ejecutarlos, con el entorno virtual activado:

```bash
pytest
```

Además, se ejecutan automáticamente en GitHub Actions con cada cambio.

## Posibles mejoras

- Separar los avisos sistémicos de los avisos por registro con un umbral explícito.
- Guardar los resultados en un almacenamiento en la nube y automatizar la ejecución.
- Ampliar a otros ficheros anuales y comunidades autónomas para comparar la calidad entre fuentes.
