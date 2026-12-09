# scrapping-coruna-corre

Pipeline completo de obtención, limpeza, integración, pseudonimización e análise de datos do circuíto de carreiras populares **Coruña Corre 2026** (Sistemas de Big Data · UD1 · P2).

---

## Índice

1. [Estructura do proxecto e execución](#1-estructura-do-proxecto-e-execución)
2. [Legalidade e protección de datos](#2-legalidade-e-protección-de-datos)
3. [Parte Base · Coruña Corre 2026](#3-parte-base--coruña-corre-2026)
   - [3.1. Descarga de datos](#31-descarga-de-datos)
   - [3.2. Calidade e limpeza de datos](#32-calidade-e-limpeza-de-datos)
   - [3.3. Integración e pseudonimización](#33-integración-e-pseudonimización)
   - [3.4. Análise de datos](#34-análise-de-datos)
4. [Partes opcionais](#4-partes-opcionais)
   - [4.1. O1 · Meteoroloxía](#41-o1--meteoroloxía)
   - [4.2. O2 · San Silvestre](#42-o2--san-silvestre)
   - [4.3. O3 · Edición anterior (2025)](#43-o3--edición-anterior-2025)
   - [4.4. O4 · Clasificación oficial do circuíto](#44-o4--clasificación-oficial-do-circuíto)
5. [Entregas por destinatario (`output/`)](#5-entregas-por-destinatario-output)
6. [Presentación](#6-presentación)
7. [Reparto do traballo e colaboración en GitHub](#7-reparto-do-traballo-e-colaboración-en-github)
8. [Uso de IA](#8-uso-de-ia)

---

## 1. Estructura do proxecto e execución

```text
scrapping-coruna-corre/
├── .env                  # Configuración (chave secreta HMAC, non subido a GitHub)
├── requirements.txt      # Dependencias de Python
├── datos/                # Os datos (excluídos de GitHub mediante .gitignore)
│   ├── clean/            # Os datos integrados e pseudonimizados
│   ├── external/         # Os datos limpos e auditados (Contrato de Datos)
│   ├── interim/          # Os datos extraídos en bruto sen anonimizar
│   └── raw/              # Os HTML e JSON tal e como chegan da web/API
├── notebooks/            # Os notebooks do proxecto
├── output/               # Entregas diferenciadas por destinatario
├── presentacion/         # Presentación en PDF para a defensa oral
├── src/                  # Código fonte modular (descarga, limpeza, integración)
└── tests/                # Probas unitarias
```

### Instalación e execución xeral

Desde a raíz do repositorio, utilizando Python 3 e un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Para a fase de integración, é necesario crear un ficheiro `.env` na raíz do proxecto (nunca subido ao repositorio) coa chave secreta compartida polo equipo:

```env
KEY="chave_secreta_compartida_polo_equipo"
```

Comprobación previa do `robots.txt`:

```bash
python -m src.descarga.legalidad
```

Execución completa do pipeline:

```bash
python -m src.main
```

---

## 2. Legalidade e protección de datos

### Comprobación do robots.txt

Antes de realizar la descarga de los datos, hemos comprobado si la web de Coruña Corre dispone de un archivo `robots.txt`.

- URL consultada: https://corunacorre.com/robots.txt
- Fecha de comprobación: 25/11/2026.
- Código de respuesta HTTP: 404 (Not Found).
- Tipo de contenido: `text/html; charset=utf-8`.

La comprobación se ha realizado mediante el script `src/descarga/legalidad.py`, utilizando la librería `requests` y un User-Agent propio.

El resultado indica que no se ha encontrado un archivo `robots.txt` en la ubicación estándar. Según el apartado 2.3.1.3 del RFC 9309, esto no establece una restricción de acceso mediante dicho protocolo.

Sin embargo, la ausencia de este archivo no implica que exista autorización para reutilizar libremente los datos. Debemos respetar igualmente las condiciones de uso de la web y la normativa de protección de datos.

Referencia: https://www.rfc-editor.org/rfc/rfc9309.html

### Aviso legal y reglamento

Hemos consultado el aviso legal de Coruña Corre y el artículo 13 del reglamento del circuito de 2026, relativo a la protección de datos personales.

El aviso legal identifica a MULTISPORTS GALICIA, S.L. como titular del dominio y establece limitaciones sobre la reproducción, distribución y almacenamiento de sus contenidos.

El artículo 13 identifica al Concello da Coruña como responsable del tratamiento de los datos personales de los participantes.

La reutilización de estos datos con fines académicos requiere comprobar que existe una base jurídica adecuada y que se respetan las condiciones de uso.

Fuentes consultadas:

- [Aviso legal](https://corunacorre.com/gl/web/nota/legal/)
- [Artículo 13 del reglamento](https://corunacorre.com/gl/page/lopd-carrera)

### Datos personales y finalidad

Los resultados de las carreras y la lista de inscritos contienen datos personales como nombres, apellidos, dorsales, categorías, posiciones y tiempos de carrera.

La finalidad prevista del tratamiento es exclusivamente académica: analizar la participación, la evolución del rendimiento deportivo y las diferencias entre los corredores inscritos en el circuito y los inscritos por prueba.

Limitaremos la extracción a la categoría Absoluta de las seis primeras carreras de la edición de 2026 y a los datos necesarios para el proyecto.

### Medidas de protección de datos

Para proteger los datos personales y realizar una extracción responsable, aplicaremos las siguientes medidas:

- Utilizar un User-Agent propio que identifique el proyecto académico.
- Establecer una pausa de 1,5 segundos entre peticiones HTTP.
- Almacenar las páginas descargadas localmente para evitar peticiones repetidas.
- Excluir mediante `.gitignore` las carpetas `datos/raw/`, `datos/interim/` y `datos/clean/`, así como el archivo `.env`.
- No mostrar nombres, apellidos ni dorsales reales en las salidas de ejecución, notebooks, capturas o presentación.
- No compartir datos personales reales con herramientas de inteligencia artificial.
- Pseudonimizar los participantes mediante HMAC-SHA256 durante la fase de integración.
- Publicar únicamente resultados que no permitan identificar a los participantes.
- Limitar el acceso a los datos personales y su conservación a lo necesario para el proyecto.

---

## 3. Parte Base · Coruña Corre 2026

### 3.1. Descarga de datos

La primera fase del pipeline consiste en obtener automáticamente los resultados de las carreras, la información de cada evento y la lista de inscritos en el circuito Coruña Corre de 2026.

#### Fuentes de datos

- Resultados de la edición: https://corunacorre.com/es/web/resultado/edicion-63
- Información de las carreras: páginas individuales de los eventos de Coruña Corre.
- Lista de inscritos: https://corunacorre.com/es/web/inscripcion/listado/

Fecha de descarga: 25/11/2026.

Se han seleccionado las seis primeras carreras del circuito y únicamente sus categorías Absolutas (2008 e anteriores). Se ha excluido la séptima carrera, Novo Mesoiro, para respetar el alcance establecido en el enunciado.

#### Estructura del código

El código de descarga se ha organizado en módulos dentro de `src/descarga/`:

| Archivo | Función |
|---|---|
| `config.py` | Configuración de rutas, URLs y parámetros de las peticiones. |
| `legalidad.py` | Comprobación de la existencia y restricciones del robots.txt. |
| `scraper.py` | Descarga de páginas HTML y gestión de la caché local. |
| `carreiras.py` | Descubrimiento de carreras, categorías Absolutas, paginación, extracción de resultados y metadatos. |
| `inscritos.py` | Extracción de inscritos y validación del contador oficial. |
| `../main.py` | Punto de entrada único para descarga, limpeza e integración. |

#### Funcionamiento

El programa parte de la página de resultados de la edición de 2026 y sigue el enlace de resultados por evento para descubrir las carreras disponibles.

A continuación, identifica la categoría Absoluta de cada carrera mediante el texto de sus enlaces, sin depender de identificadores ni posiciones establecidos manualmente.

Para recorrer las clasificaciones, sigue el enlace habilitado `Siguiente` hasta alcanzar la última página. De esta forma, no necesita conocer previamente el número de páginas.

Las peticiones se realizan mediante `requests`, utilizando un User-Agent propio, un tiempo máximo de espera de 20 segundos y una pausa de 1,5 segundos.

Cada página se almacena en bytes dentro de `datos/raw/`. Si el archivo ya existe, se reutiliza su contenido sin realizar otra petición HTTP.

Los resultados extraídos se guardan en `datos/interim/` mediante pandas, respetando el contrato de datos acordado por el grupo.

#### Ejecución de la descarga

También es posible ejecutar las extracciones de forma independiente desde sus módulos:

```bash
python -m src.descarga.carreiras
python -m src.descarga.inscritos
```

#### Resultados obtenidos

| Carrera | Páginas HTML | Filas extraídas |
|---|---:|---:|
| Torre de Hércules | 60 | 1489 |
| Matogrande - Xuxán | 38 | 929 |
| San Pedro de Visma | 32 | 795 |
| Os Rosales | 35 | 875 |
| Volta a Oza | 27 | 659 |
| Ventorrillo | 26 | 643 |
| **Total** | **218** | **5390** |

La lista de inscritos se ha obtenido recorriendo 94 páginas y extrayendo 2345 registros, coincidiendo exactamente con el contador publicado por la web.

#### Contrato de datos

Los archivos generados en `datos/interim/` son:

| Archivo | Columnas |
|---|---|
| `carreira_01_raw.csv` a `carreira_06_raw.csv` | puesto, dorsal, nome, apelidos, p_sexo, p_categoria, tempo |
| `carreiras_raw.csv` | orde, nome, fecha |
| `inscritos_raw.csv` | nome, apelidos, dorsal |

Todos los CSV se generan con codificación UTF-8, separador de coma y sin incluir el índice de pandas.

Los nombres, apellidos, posiciones y tiempos se conservan sin aplicar transformaciones de limpieza, ya que estas corresponden a la siguiente fase del pipeline.

Las fechas de las carreras se representan mediante el formato `dd/mm/yyyy`.

En la lista de inscritos no se incorporan al CSV los campos relativos al pago y al estado de inscripción, puesto que no forman parte del contrato de datos.

#### Validación de la descarga

Se han realizado las siguientes comprobaciones:

- Descubrimiento de las siete carreras y selección de las seis primeras.
- Localización automática de las seis categorías Absolutas.
- Ausencia de URLs y páginas completas repetidas durante la paginación.
- Validación de las cabeceras de las tablas.
- Coherencia entre el número de páginas y las filas extraídas.
- Comprobación del orden cronológico de las carreras.
- Coincidencia entre el número de inscritos extraídos y el contador oficial.
- Verificación de las columnas de los ocho CSV.
- Comprobación de la protección de los archivos mediante `.gitignore`.

También se ha ejecutado el pipeline completo bloqueando las peticiones HTTP mediante `unittest.mock`. El resultado ha sido satisfactorio: se han regenerado los ocho CSV sin realizar ninguna llamada a `requests.get()`.

#### Pruebas automatizadas

Se han desarrollado ocho pruebas unitarias en `tests/test_descarga.py`, utilizando datos ficticios y peticiones HTTP simuladas.

Para ejecutarlas:

```bash
python -m unittest discover -s tests -p "test_descarga.py" -v
```

Resultado obtenido:

- Pruebas ejecutadas: 8.
- Pruebas superadas: 8.
- Errores: 0.

Las pruebas permiten comprobar el funcionamiento de la descarga, la caché, la extracción de tablas, la paginación y el contador de inscritos sin necesidad de conectarse a la web.

#### Protección de los archivos generados

Los HTML originales y los CSV intermedios contienen datos personales, por lo que no se incluyen en el repositorio.

Cada integrante del grupo puede generar los archivos localmente mediante el código proporcionado, evitando publicar los datos personales en GitHub.

---

### 3.2. Calidade e limpeza de datos

Este módulo (`src/limpeza`) encárgase de perfilar, limpar, normalizar e auditar os datos en bruto almacenados en `datos/interim/` para xerar os conxuntos de datos finais en `datos/external/`, cumprindo estritamente co **Contrato de Datos** e coa protección de datos persoais (**RGPD**).

#### Estrutura do módulo

* **`src/limpeza/config.py`**: Define as rutas de entrada/saída (`INTERIM_DIR`, `EXTERNAL_DIR`), os esquemas de columnas esixidos polo contrato e os limiares de validación temporal ($600\text{ s}$ a $14\,400\text{ s}$).
* **`src/limpeza/normalizadores.py`**: Contén as funcións puras de transformación e estandarización:
  * *Textos (`nome`, `apelidos`, nomes de carreira)*: Conversión a `MAIÚSCULAS`, eliminación de tildes/diacríticos mediante descomposición Unicode (`NFD`) e colapso de espazos dobres.
  * *Dorsais (`dorsal`)*: Limpeza de cadeas nulas (`"nan"`, `"None"`) e eliminación de sufixos decimais (`.0`).
  * *Desagregación de columnas mesturadas*: Separación mediante expresións regulares de `p_sexo` (ex. `M-3` $\rightarrow$ `sexo="M"`, `p_sexo=3`) e `p_categoria` (ex. `MS2M-1` $\rightarrow$ `categoria="MS2M"`, rescate de `sexo` se faltaba e `p_categoria=1`).
  * *Categorías especiais*: Unificación de variantes baixo `"ESPECIAL"` e `"SEN CATEGORIA"` sen descartar participantes.
  * *Tempos (`tempo`)*: Conversión de `HH:MM:SS` ou `MM:SS` a segundos (`float64`). Os rexistros faltantes, con formato inválido ou fóra de rango biolóxico convértense a `NaN` mantendo a fila do corredor para non alterar os conteos de participación.
  * *Datas (`fecha`)*: Estandarización ao formato estrito `dd/mm/yyyy`.
* **`src/limpeza/limpador.py`**: Orquestra o pipeline completo de limpeza e eliminación de duplicados para carreiras individuais, inscritos, metadatos, meteoroloxía, San Silvestre, edición anterior e clasificación oficial.
* **`src/limpeza/perfilado.py`**: Xera o perfilado previo de calidade e realiza a auditoría final de esquema, tipos de datos (`dtypes`), nulos e normalización sobre `datos/external/` sen expoñer nomes nin apelidos.
* **`src/main.py`**: Punto de entrada único para executar o pipeline completo por liña de comandos.

#### Contrato de datos de saída

Arquivos xerados en `datos/external/`:

| Arquivo | Columnas e tipos (`dtype`) |
| :--- | :--- |
| `carreira_01_clean.csv` a `carreira_06_clean.csv` | `p_absoluto` (`Int64`), `dorsal` (`string`), `nome` (`string`), `apelidos` (`string`), `sexo` (`string`), `p_sexo` (`Int64`), `categoria` (`string`), `p_categoria` (`Int64`), `tempo` (`float64`) |
| `inscritos_clean.csv` | `nome` (`string`), `apelidos` (`string`), `dorsal` (`string`) |
| `carreiras_clean.csv` | `orde` (`Int64`), `nome` (`string`), `fecha` (`string`) |

#### Informe de calidade e validación

O perfilado previo, o informe de decisións de limpeza por dimensión de calidade (completitude, validez, consistencia, unicidade e exactitude) e a auditoría automática de todos os ficheiros limpos documéntanse de forma executable en `notebooks/02_calidade_e_limpeza.ipynb`.

---

### 3.3. Integración e pseudonimización

O módulo `src/integracion/integrar.py` encárgase de consolidar as probas limpas, identificar a modalidade de participación de cada corredor, ligar as persoas ao longo do circuíto, pseudonimizar os rexistros sensibles e xerar tanto as táboas limpas finais en `datos/clean/` como as entregas diferenciadas en `output/`.

#### Unión e cruzamento cos inscritos

- **Consolidación (`pd.concat`)**: Únense os seis ficheiros limpos (`carreira_01_clean.csv` a `carreira_06_clean.csv`) nun único conxunto de **5.390 participacións**, engadindo a columna identificadora de proba (`carreira`) e asegurando tipos enteiros anulables (`Int64`) en `p_absoluto`, `p_sexo` e `tempo`.
- **Cruzamento coa lista de inscritos (`pd.merge` con `validate="m:1"` e `indicator=True`)**: Crúzase a táboa consolidada cos dorsais únicos de `inscritos_clean.csv` (2.345 inscritos). As coincidencias (`_merge == "both"`) etiquétanse como `tipo = "circuito"` (**3.856 participacións**) e o resto como `tipo = "proba"` (**1.534 participacións**).

#### Ligazón de persoas e análise de erros

- **Comprobación da fiabilidade do dorsal**: Na modalidade `proba` detectáronse **302 dorsais reutilizados** por persoas distintas entre diferentes carreiras e **192 corredores por proba** que participaron con dorsais distintos ao longo do ano. Polo tanto, o dorsal **non é fiable** fóra dos inscritos no circuíto.
- **Regra de clave aplicada**:
  - Se `tipo == "circuito"`: o dorsal é fixo durante todo o ano, polo que se emprega `DORSAL_<dorsal>`.
  - Se `tipo == "proba"`: ao non ser fiable o dorsal, emprégase o nome completo normalizado (`NOME_<nome> <apelidos>`).
- **Casos dubidosos e limitacións**:
  - Detectáronse **0 casos dubidosos** (ningunha clave repetida dentro dunha mesma carreira).
  - *Falsos positivos*: Poderían producirse unicamente se dúas persoas homónimas exactas participasen na modalidade `proba` en carreiras distintas.
  - *Falsos negativos*: Poden ocorrer se un corredor `proba` presenta variacións ortográficas ou un só apelido entre carreiras, ou se unha persoa corre inicialmente unha proba solta (`NOME_...`) e posteriormente se inscribe no circuíto (`DORSAL_...`).

#### Pseudonimización (HMAC-SHA256) e táboas de saída

- Cada `clave_persoa` substitúese por un código hexadecimal de 12 caracteres calculado mediante **HMAC-SHA256** utilizando a variable secreta `KEY` definida no ficheiro `.env` local.
- Elimínanse as columnas identificativas (`nome`, `apelidos`, `dorsal` e claves auxiliares) e expórtanse en `datos/clean/`:
  - `participacions.csv`: **5.390 filas** verificadas mediante `assert` (sen perda nin duplicación de rexistros) coas columnas `p_absoluto, persoa, carreira, sexo, p_sexo, categoria, p_categoria, tempo, tipo`.
  - `carreiras.csv`: **6 filas** cos metadatos das probas (`orde, nome, fecha`).

---

### 3.4. Análise de datos

O análise de datos pódese atopar no caderno `analise.ipynb` na carpeta `notebooks/`, onde diversas gráficas están acompañadas de comentarios razoados. Para poder executar o caderno en caso de que non mostre as execucións, será necesario executar primeiro o script `main.py` para obter os datos.

O análise do notebook centrase nos seguintes tres apartados:

> - **Participación**: Evolución por sexo ao longo das 6 carreiras, distribución por categorías de idade e diferenzas entre sexos.
> - **Inscritos no circuíto vs. corredores por proba**: Porcentaxes por carreira, media de carreiras por persoa inscrita, abandonos, repetición de corredores por proba e comparativa de postos medios.
> - **Rendemento**: Distribución de tempos por categoría e sexo, comparativa de mellora entre a primeira e a última carreira e xustificación metodolóxica do uso do ritmo (`s/km`) ou percentil fronte ao tempo bruto debido ás distintas distancias das probas.

---

## 4. Partes opcionais

### 4.1. O1 · Meteoroloxía

#### Descarga de datos

##### Fuente de datos

Para obtener los datos meteorológicos históricos se utiliza la API pública de MeteoGalicia, concretamente el servicio de datos diarios de estaciones meteorológicas.

- Fuente: MeteoGalicia (Xunta de Galicia).
- Estación: Coruña-Torre de Hércules.
- Identificador de estación: 10157.
- Fecha de descarga: 03/12/2026.
- Temperatura media diaria: `TA_AVG_1.5m`.
- Precipitación acumulada diaria: `PP_SUM_1.5m`.

[Documentación de la API](https://www.meteogalicia.gal/datosred/infoweb/meteo/docs/rss/JSON_EstacionsDiarios_es.pdf)

##### Funcionamiento

El módulo `src/descarga/meteoroloxia.py` obtiene automáticamente las fechas de las seis carreras a partir de `datos/interim/carreiras_raw.csv`.

Para realizar las peticiones HTTP se reutiliza la función `descargar()` de `scraper.py`, manteniendo el User-Agent propio, el timeout de 20 segundos, la pausa de 1,5 segundos y el sistema de caché local.

Las respuestas originales de la API se almacenan en formato JSON en `datos/raw/meteoroloxia/`.

Las mediciones se identifican mediante el código del parámetro, sin depender de su posición en la respuesta. También se comprueba que la fecha y la estación coincidan con las solicitadas.

Se conservan los códigos de validación originales de MeteoGalicia para su posterior tratamiento durante la fase de limpieza.

##### Ejecución

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m src.descarga.meteoroloxia
```

Es necesario disponer previamente del archivo `datos/interim/carreiras_raw.csv`, generado durante la fase de descarga principal.

No se necesitan nuevas dependencias, claves de API ni variables de entorno.

##### Contrato de datos

Archivo generado: `datos/interim/meteoroloxia_raw.csv`.

| Campo | Descripción |
|---|---|
| orde | Orden de la carrera dentro del circuito. |
| fecha | Fecha de celebración en formato dd/mm/yyyy. |
| id_estacion | Identificador de la estación meteorológica. |
| nome_estacion | Nombre de la estación. |
| temperatura_c | Temperatura media diaria en grados Celsius. |
| precipitacion_mm | Precipitación acumulada diaria en milímetros. |
| validacion_temperatura | Código de validación de la temperatura. |
| validacion_precipitacion | Código de validación de la precipitación. |

El CSV se genera con codificación UTF-8, separador de coma y sin índice de pandas.

##### Resultados obtenidos

| Carrera | Fecha | Temperatura (°C) | Precipitación (mm) |
|---|---|---:|---:|
| Torre de Hércules | 14/03/2026 | 11.92 | 2.6 |
| Matogrande - Xuxán | 12/04/2026 | 11.05 | 5.9 |
| San Pedro de Visma | 10/05/2026 | 14.18 | 17.5 |
| Os Rosales | 31/05/2026 | 17.75 | 0.0 |
| Volta a Oza | 13/09/2026 | 20.69 | 0.0 |
| Ventorrillo | 25/10/2026 | 18.19 | 0.3 |

Se han obtenido seis registros meteorológicos, con ocho columnas y sin valores ausentes.

Las doce mediciones presentan un código de validación 1 (válido original).

##### Pruebas y validación

Se han implementado ocho pruebas unitarias en `tests/test_meteoroloxia.py` para comprobar:

- Construcción de las URLs de consulta.
- Lectura y ordenación de las carreras.
- Detección de carreras repetidas.
- Extracción de las mediciones.
- Tratamiento de mediciones ausentes.
- Detección de fechas incorrectas.
- Detección de estaciones incorrectas.
- Descarga e interpretación de respuestas JSON simuladas.

Para ejecutar las pruebas:

```bash
python -m unittest discover -s tests -p "test_meteoroloxia.py" -v
```

Resultado: 8 pruebas superadas y 0 errores.

También se han ejecutado correctamente las ocho pruebas de la descarga original.

Se ha comprobado la reproducibilidad del proceso bloqueando las peticiones HTTP mediante unittest.mock. El programa ha regenerado un CSV idéntico al original utilizando exclusivamente la caché local, sin realizar peticiones HTTP.

##### Limitaciones

Los datos representan la temperatura media y la precipitación acumulada del día completo, no exclusivamente de las horas durante las que se celebra cada carrera.

Se utiliza una misma estación meteorológica como referencia para las seis carreras, por lo que pueden existir pequeñas diferencias respecto a las condiciones de cada recorrido.

El reducido número de carreras analizadas limita las conclusiones estadísticas y no permite establecer relaciones causales entre las condiciones meteorológicas y la participación o el rendimiento.

#### Limpeza e calidade de datos

##### Funcionamento

O módulo `src/limpeza/` procesa `datos/interim/meteoroloxia_raw.csv` mediante `limpar_meteoroloxia()` e xera `datos/external/meteoroloxia_clean.csv` segundo o Contrato de Datos:

- **Tipado e datas**: Conversión de `orde` a `Int64`, estandarización de `fecha` ao formato `dd/mm/yyyy` e limpeza de `id_estacion`, `validacion_temperatura` e `validacion_precipitacion` como cadeas (`string`) sen sufixos decimais.
- **Normalización textual**: Conversión de `nome_estacion` a maiúsculas sen tildes nin espazos dobres (`CORUNA-TORRE DE HERCULES`).
- **Control de medicións inválidas**: Validación dos códigos de MeteoGalicia (`lnCodigoValidacion`) e dos limiares físicos razoables ($-15\,^\circ\text{C}$ a $45\,^\circ\text{C}$ e $0\,\text{mm}$ a $300\,\text{mm}$), transformando medicións inválidas ou valores sentinela (como `-9999`) en `NaN` sen eliminar a fila da proba.
- **Variable derivada (`chuvia`)**: Creación da columna booleana (`boolean`) que indica `True` cando `precipitacion_mm > 0`, `False` cando é `0.0` e `pd.NA` se falta o dato.

##### Contrato de datos de saída

Arquivo xerado: `datos/external/meteoroloxia_clean.csv`.

| Campo | Tipo (`dtype`) | Descrición |
| :--- | :--- | :--- |
| `orde` | `Int64` | Orde da carreira dentro do circuíto. |
| `fecha` | `string` | Data da proba en formato `dd/mm/yyyy`. |
| `id_estacion` | `string` | Identificador da estación meteorolóxica (`10157`). |
| `nome_estacion` | `string` | Nome normalizado da estación (`CORUNA-TORRE DE HERCULES`). |
| `temperatura_c` | `float64` | Temperatura media diaria en graos Celsius. |
| `precipitacion_mm` | `float64` | Precipitación acumulada diaria en milímetros. |
| `validacion_temperatura` | `string` | Código de validación da temperatura (`1`). |
| `validacion_precipitacion` | `string` | Código de validación da precipitación (`1`). |
| `chuvia` | `boolean` | Indicador booleano de precipitación (`True` nas carreiras 1, 2, 3 e 6; `False` nas 4 e 5). |

##### Validación

O ficheiro `meteoroloxia_clean.csv` superou a auditoría automática de esquema, tipos e normalización (`auditar_taboa_clean` en `notebooks/02_calidade_e_limpeza.ipynb`) e as probas unitarias en `tests/test_limpeza.py` (probando medicións válidas, códigos inválidos `9`/`0` e valores sentinela).

#### Integración

- **Unión 1:1 coas carreiras (`pd.merge` por `orde`)**: Crúzanse os metadatos limpos de `carreiras.csv` con `datos/external/meteoroloxia_clean.csv` validando unha relación estrita `1:1` sobre as seis probas.
- **Saída (`datos/clean/carreiras_meteoroloxia.csv`)**: Ficheiro de 6 filas coas columnas do contrato de datos (`orde, nome, fecha, id_estacion, nome_estacion, temperatura_c, precipitacion_mm, validacion_temperatura, validacion_precipitacion, chuvia`), mantendo intacto o ficheiro base `carreiras.csv`.

#### Análise

O análise dos datos obtidos podese atopar no notebook `analise_meteoroloxia`, onde se poden visualizar diversas gráficas que relacionan a información obtida cos resultados e a participación.

En xeral, a conclusión final da análise é que non se dispón de suficintes puntos de datos en respecto ás carreiras para chegar a conclusións sólidas.

---

### 4.2. O2 · San Silvestre

#### Descarga de datos

##### Fuente de datos y legalidad

- Web: https://sansilvestrecoruna.com/
- Edición seleccionada: 2025.
- Fecha de celebración: 31/12/2025.
- Fecha de descarga: 03/12/2026.
- Evento: SAN SILVESTRE A CORUÑA 2025.
- Competición: Carrera principal (Absoluta y Andaina).

Se ha comprobado el archivo robots.txt del dominio, obteniendo una redirección a la versión en gallego y una respuesta HTTP 404.

La ausencia de robots.txt no implica autorización para reutilizar los datos. El docente ha confirmado que la autorización para la extracción académica incluye esta fuente.

Se mantienen las medidas de extracción responsable utilizadas en la parte obligatoria: User-Agent propio, timeout de 20 segundos, pausa de 1,5 segundos entre peticiones y caché local.

##### Refactorización y reutilización de código

Para evitar duplicar código, se ha refactorizado la función descargar_resultados() del módulo src/descarga/carreiras.py.

La nueva función descargar_clasificacion() permite parametrizar:

- URL inicial de la clasificación.
- Carpeta de almacenamiento de los HTML originales.
- Prefijo de los archivos de caché.
- Ruta del CSV de salida.

Se mantiene la función descargar_resultados() como interfaz compatible con el pipeline original de Coruña Corre.

También se reutilizan las funciones obtener_soup(), extraer_filas() y obtener_siguiente_pagina(), conservando las validaciones de paginación, contenido repetido y coherencia del número de filas.

La refactorización se ha validado regenerando los seis CSV originales de Coruña Corre en un directorio temporal:

- 6 carreras comprobadas.
- 5390 participaciones.
- 6 CSV idénticos a los originales.
- 0 peticiones HTTP.
- Archivos originales no modificados.

##### Funcionamiento

El módulo src/descarga/san_silvestre.py localiza automáticamente la edición de 2025 desde el histórico de resultados.

Posteriormente descubre el enlace de la carrera principal, excluyendo las modalidades independientes de Marcha Nórdica y CanSilvestre.

Se recorren todas las páginas de resultados hasta finalizar la paginación, sin establecer manualmente el número de páginas ni de participantes.

Los HTML originales se almacenan en datos/raw/san_silvestre/.

##### Ejecución

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m src.descarga.san_silvestre
```

La descarga es independiente del pipeline principal y no necesita nuevas dependencias ni variables de entorno.

##### Contrato de datos

Archivo generado: datos/interim/san_silvestre_raw.csv.

| Campo | Descripción |
|---|---|
| puesto | Posición en la clasificación publicada. |
| dorsal | Dorsal de la persona participante. |
| nome | Nombre original. |
| apelidos | Apellidos originales. |
| p_sexo | Posición y código de sexo publicados. |
| p_categoria | Posición y código de categoría publicados. |
| tempo | Tiempo original publicado. |

Se conservan los valores originales de la fuente, sin realizar transformaciones correspondientes a la fase de limpieza.

El CSV utiliza codificación UTF-8, separador de coma y no incluye el índice de pandas.

##### Resultados obtenidos

| Indicador | Resultado |
|---|---:|
| Páginas de resultados | 215 |
| Filas por página completa | 25 |
| Filas de la última página | 16 |
| Resultados extraídos | 5366 |
| Columnas | 7 |
| Dorsales distintos | 5366 |
| Filas duplicadas | 0 |
| Campos vacíos | 0 |
| Tamaño de los HTML almacenados | 24 MB |
| Tamaño aproximado del CSV | 293 KB |

##### Pruebas y validación

Se han implementado seis pruebas en tests/test_san_silvestre.py:

- Descubrimiento de la edición correcta.
- Descubrimiento de la carrera principal.
- Detección de ediciones ausentes.
- Detección de competiciones ambiguas.
- Ejecución completa mediante HTML ficticios.
- Detección de páginas repetidas.

Para ejecutar las pruebas:

```bash
python -m unittest discover -s tests -p "test_san_silvestre.py" -v
```

Resultado: 6 pruebas superadas y 0 errores.

También se han ejecutado correctamente las 8 pruebas originales de descarga.

Se ha validado la reproducibilidad del proceso bloqueando las peticiones HTTP y regenerando el CSV en un directorio temporal a partir de la caché real.

El CSV obtenido contiene los mismos 5366 registros y es idéntico byte a byte al original.

##### Protección de datos

Los HTML originales y los CSV contienen datos personales y permanecen exclusivamente en el entorno local.

Las carpetas datos/raw/ y datos/interim/ están excluidas del control de versiones mediante .gitignore.

Las pruebas automatizadas utilizan exclusivamente datos ficticios.

##### Limitaciones

La clasificación principal incluye tanto la categoría Absoluta como la Andaina, con participantes nacidos en 2014 y anteriores.

Las categorías de edad pueden diferir de las utilizadas en Coruña Corre, por lo que su equivalencia deberá estudiarse durante la limpieza.

Los dorsales no constituyen una clave común entre ambas competiciones. La vinculación posterior deberá basarse en nombres normalizados y pseudonimizados, teniendo en cuenta posibles homónimos, errores ortográficos y coincidencias ambiguas.

#### Limpeza e calidade de datos

##### Funcionamento

O módulo `src/limpeza/` procesa `datos/interim/san_silvestre_raw.csv` mediante `limpar_san_silvestre()` (reutilizando `limpar_carreira()`) e xera `datos/external/san_silvestre_clean.csv` segundo o Contrato de Datos:

- **Desagregación e tipado**: Conversión de `puesto` a `p_absoluto` (`Int64`), limpeza de `dorsal` (`string`) e separación mediante expresións regulares de `p_sexo` e `p_categoria` nas súas compoñentes (`sexo`, `p_sexo`, `categoria`, `p_categoria`).
- **Normalización textual e categorías especiais**: Estandarización de `nome` e `apelidos` a maiúsculas sen tildes nin espazos dobres. Ampliación de `normalizar_categoria_especial()` para mapear os 7 rexistros sen categoría nin sexo (`p_sexo="—"` e `p_categoria="NO-1"` a `"NO-7"`) como `"SEN CATEGORIA"` mantendo `NaN` en `sexo` e `p_sexo` sen descartar participacións.
- **Tempos**: Conversión dos 5.366 tempos a segundos (`float64`), comprobando que o 100% se atopan dentro do rango biolóxico válido.

##### Contrato de datos de saída

Arquivo xerado: `datos/external/san_silvestre_clean.csv`.

| Campo | Tipo (`dtype`) | Descrición |
| :--- | :--- | :--- |
| `p_absoluto` | `Int64` | Posto na clasificación xeral absoluta. |
| `dorsal` | `string` | Dorsal da persoa participante. |
| `nome` | `string` | Nome normalizado (maiúsculas sen tildes). |
| `apelidos` | `string` | Apelidos normalizados (maiúsculas sen tildes). |
| `sexo` | `string` | Sexo (`M`, `F` ou `<NA>` nos 7 rexistros sen categoría). |
| `p_sexo` | `Int64` | Posto por sexo (`<NA>` se non consta sexo). |
| `categoria` | `string` | Código de categoría normalizado (21 valores únicos). |
| `p_categoria` | `Int64` | Posto dentro da súa categoría. |
| `tempo` | `float64` | Tempo total en segundos. |

##### Validación

O ficheiro `san_silvestre_clean.csv` (5.366 filas, 0 duplicados) superou a auditoría automática de esquema, tipos e normalización (`auditar_taboa_clean` en `notebooks/02_calidade_e_limpeza.ipynb`).

#### Integración

- **Ligazón sen clave común (`NOME_<nome> <apelidos>` + HMAC-SHA256)**: Ao non existir dorsal compartido entre a San Silvestre e Coruña Corre, crúzan-se os 5.366 rexistros limpos de `san_silvestre_clean.csv` cos participantes de Coruña Corre 2026 e con `inscritos_clean.csv` empregando o nome completo normalizado e pseudonimizado co mesmo segredo HMAC-SHA256.
- **Auditoría de ligazón (`estado_ligazon`)**: Clasifícase cada corredor en `"ligado_unico"` (coincidencia sen ambigüidades), `"sen_coincidencia"` (non participou en Coruña Corre 2026) ou `"ambiguo_homonimo"` (cando existe máis dunha persoa distinta co mesmo nome e apelidos exactos en Coruña Corre, permitindo cuantificar posibles falsos positivos).
- **Saída (`datos/clean/san_silvestre_integrada.csv`)**: Ficheiro de 5.366 filas sen nomes nin dorsais coas columnas `persoa, sexo, categoria, p_absoluto, tempo, participou_coruna_corre, inscrito_circuito, num_carreiras_coruna_corre, estado_ligazon` (`[ENCHER: participantes CC 2026, inscritos circuíto e casos ambiguos amosados pola consola ao executar]`).

#### Análise

A análise dos datos obtidos pódese atopar no notebook `analise_san_silvestre`, onde se analiza a relación entre os corredores da San Silvestre e do circuito de Coruña Corre.

---

### 4.3. O3 · Edición anterior (2025)

#### Descarga de datos

##### Fuente de datos

Se utiliza el histórico oficial del circuito Coruña Corre:

- Edición 2025: https://corunacorre.com/es/web/resultado/edicion-58
- Edición 2026: https://corunacorre.com/es/web/resultado/edicion-63

Se descargan las siete carreras de la edición 2025,
seleccionando exclusivamente sus clasificaciones absolutas.

##### Refactorización y reutilización de código

Se generalizan las funciones de descubrimiento de carreras,
categorías y extracción de metadatos de `carreiras.py`,
permitiendo trabajar con diferentes ediciones sin duplicar código.

Las funciones conservan su comportamiento original cuando
se ejecutan sin parámetros adicionales.

Se reutiliza el motor genérico `descargar_clasificacion()`,
desarrollado durante la parte opcional O2.

También se separa la obtención del HTML informativo de la
extracción de fechas y distancias, permitiendo reutilizar
la misma respuesta para ambos datos.

##### Funcionamiento

1. Descubrimiento de las siete carreras de 2025.
2. Localización automática de sus categorías absolutas.
3. Extracción de fechas y distancias oficiales.
4. Extracción de las distancias de las seis carreras de 2026.
5. Descarga paginada de los resultados históricos.
6. Generación de los CSV conforme al contrato de datos.

Se mantienen las medidas de descarga responsable:
User-Agent identificativo, pausa de 1,5 segundos,
timeout de 20 segundos y reutilización de la caché local.

##### Ejecución

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m src.descarga.edicion_anterior
```

##### Contrato de datos

Los HTML originales de 2025 se almacenan en:

`datos/raw/edicion_2025/`

Los CSV históricos se almacenan en:

`datos/interim/edicion_2025/`

| Archivo | Columnas |
|---|---|
| carreira_01_raw.csv a carreira_07_raw.csv | puesto, dorsal, nome, apelidos, p_sexo, p_categoria, tempo |
| carreiras_raw.csv | orde, nome, fecha, distancia_m |

También se genera el archivo:

`datos/interim/distancias_2026_raw.csv`

Con las columnas:

- orde
- distancia_m

Todos los CSV utilizan codificación UTF-8 y separador coma.

##### Resultados obtenidos

| Carrera | Fecha | Distancia (m) | Páginas | Participaciones |
|---|---|---:|---:|---:|
| Torre de Hércules | 15/03/2025 | 6625 | 63 | 1562 |
| Matogrande - Xuxán | 06/04/2025 | 6510 | 38 | 930 |
| San Pedro de Visma | 11/05/2025 | 6490 | 26 | 646 |
| Os Rosales | 01/06/2025 | 5935 | 32 | 798 |
| Volta a Oza | 14/09/2025 | 6250 | 27 | 653 |
| Ventorrillo | 26/10/2025 | 5050 | 29 | 701 |
| Novo Mesoiro | 23/11/2025 | 5535 | 23 | 567 |
| **Total** | | | **238** | **5857** |

Se han generado nueve CSV:

- Siete archivos de resultados históricos.
- Un archivo de metadatos de 2025.
- Un archivo de distancias de 2026.

Las siete clasificaciones presentan cero filas completamente
duplicadas y cero campos vacíos.

##### Comparación de distancias

| Carrera | 2025 (m) | 2026 (m) |
|---|---:|---:|
| Torre de Hércules | 6625 | 6625 |
| Matogrande | 6510 | 6540 |
| San Pedro de Visma | 6490 | 6395 |
| Os Rosales | 5935 | 5935 |
| Volta a Oza | 6250 | 6250 |
| Ventorrillo | 5050 | 5850 |

Las diferencias de distancia justifican la utilización
del ritmo en segundos por kilómetro durante el análisis
comparativo, en lugar de comparar directamente los tiempos.

##### Pruebas y validación

Se incorporan ocho nuevas pruebas automatizadas en
`tests/test_edicion_anterior.py`.

Estas pruebas comprueban:

- Retrocompatibilidad con la edición 2026.
- Descubrimiento de la edición histórica.
- Extracción de fechas y distancias.
- Detección de distancias ausentes o ambiguas.
- Extracción de metadatos desde caché.
- Generación de las siete clasificaciones históricas.

Se han superado las 30 pruebas automatizadas de descarga:

- Descarga original: 8 pruebas.
- Meteorología: 8 pruebas.
- San Silvestre: 6 pruebas.
- Edición anterior: 8 pruebas.

Adicionalmente, se regeneraron los nueve CSV reales en
un directorio temporal, obteniendo archivos idénticos
byte a byte a los originales.

Durante esta comprobación se bloquearon las peticiones HTTP,
confirmando que todo el proceso puede reproducirse desde
la caché local.

Los archivos originales permanecieron intactos y se comprobó
la compatibilidad de los metadatos de 2026.

##### Protección de datos

Los HTML y CSV con datos personales permanecen exclusivamente
en el entorno local y están excluidos mediante `.gitignore`.

Las pruebas automatizadas utilizan datos ficticios.

##### Limitaciones

La edición histórica incluye siete carreras, mientras que
la parte obligatoria de 2026 incluye seis.

Para realizar comparaciones equivalentes deben seleccionarse
las carreras comunes a ambas ediciones.

Los dorsales no constituyen una clave común entre diferentes
ediciones. La identificación de participantes deberá realizarse
durante la integración mediante criterios de normalización y
pseudonimización, contemplando posibles coincidencias ambiguas.

El ritmo por kilómetro permite ajustar las diferencias de
distancia, aunque no elimina otros factores como el desnivel,
las características del recorrido o las condiciones ambientales.

#### Limpeza e calidade de datos

##### Funcionamento

O módulo `src/limpeza/` procesa os datos históricos de 2025 (`datos/interim/edicion_2025/`) e as distancias oficiais de 2026 (`datos/interim/distancias_2026_raw.csv`) xerando os 9 ficheiros limpos en `datos/external/` segundo o Contrato de Datos:

- **Metadatos históricos (`limpar_carreiras_2025()`) e distancias 2026 (`limpar_distancias_2026()`)**: Tipado estrito de `orde` e `distancia_m` a `Int64`, normalización de `nome` a maiúsculas sen tildes e estandarización de `fecha` ao formato `dd/mm/yyyy`.
- **Clasificacións históricas de 2025 (`carreira_01_clean.csv` a `carreira_07_clean.csv`)**: Reutilización de `limpar_carreira()` sobre os 5.857 rexistros das sete probas para separar sexo, categoría e postos, normalizar nomes e apelidos e mapear os 24 rexistros sen categoría (`"NO"` / `"—"`) como `"SEN CATEGORIA"` mantendo `NaN` en `sexo` e `p_sexo`.
- **Control de tempos anómalos**: Detección e conversión a `NaN` de 6 rexistros con tempos superiores a 10 horas (`10:28:19` a `10:51:54`) na carreira 5 (Volta a Oza 2025) debidos a erros de lectura de chip, conservando as filas para non alterar a participación.

##### Contrato de datos de saída

Arquivos xerados en `datos/external/`:

| Arquivo | Columnas e tipos (`dtype`) |
| :--- | :--- |
| `edicion_2025/carreira_01_clean.csv` a `carreira_07_clean.csv` | `p_absoluto` (`Int64`), `dorsal` (`string`), `nome` (`string`), `apelidos` (`string`), `sexo` (`string`), `p_sexo` (`Int64`), `categoria` (`string`), `p_categoria` (`Int64`), `tempo` (`float64`) |
| `edicion_2025/carreiras_clean.csv` | `orde` (`Int64`), `nome` (`string`), `fecha` (`string`), `distancia_m` (`Int64`) |
| `distancias_2026_clean.csv` | `orde` (`Int64`), `distancia_m` (`Int64`) |

##### Validación

Os 9 ficheiros xerados (5.857 participacións históricas de 2025, 7 metadatos de 2025 e 6 distancias de 2026) superaron a auditoría automática de esquema, tipos e normalización (`auditar_taboa_clean` en `notebooks/02_calidade_e_limpeza.ipynb`).

#### Integración

- **Consolidación interanual (2025 + 2026)**: Únense as 7 probas limpas de 2025 (5.857 participacións) e as 6 probas de 2026 (5.390 participacións) nun conxunto de **11.247 rexistros**, xunto cos seus metadatos e distancias oficiais.
- **Ligazón entre edicións e cálculo de ritmo (`ritmo_s_km`)**: Como os dorsais cambian dun ano a outro, líganse as persoas entre edicións mediante o nome completo normalizado (`NOME_<nome> <apelidos>`) pseudonimizado con HMAC-SHA256 (`[ENCHER: número de persoas que repiten entre edicións amosado pola consola]`). Crúzase cada participación coa distancia da proba para calcular o ritmo en segundos por quilómetro (`tempo / (distancia_m / 1000)`).
- **Saídas en `datos/clean/`**:
  - `carreiras_historico.csv`: **13 filas** (7 de 2025 + 6 de 2026) coas columnas `edicion, orde, nome, fecha, distancia_m`.
  - `participacions_historico.csv`: **11.247 filas** sen nomes nin dorsais coas columnas `edicion, persoa, carreira, orde, p_absoluto, sexo, p_sexo, categoria, p_categoria, tempo, ritmo_s_km`.

#### Análise

A análise dos datos obtidos pódese atopar no notebook `analise_anterior`, onde ademais se atopan varias gráficas e copilacións de datos para entender mellor a evolución da participación e do rendemento con respecto á edición do ano pasado.

---

### 4.4. O4 · Clasificación oficial do circuíto

#### Descarga de datos

##### Fuentes de datos

Se utiliza la clasificación oficial del circuito Coruña Corre 2026:

- https://corunacorre.com/es/web/resultado/edicion-63/clasificaciones
- https://corunacorre.com/es/web/resultado/edicion-63/clasificacion/157

También se recuperan los resultados de la categoría absoluta
de Novo Mesoiro, séptima carrera del circuito.

Reglamento oficial:

https://ccnorte.com/uploads/eventos/liga-reglamento-69a1a19e9c6f3.pdf

##### Refactorización y reutilización de código

Se amplía el motor genérico `descargar_clasificacion()`
mediante un parámetro opcional `extractor`, que permite
utilizar diferentes funciones de extracción según la
estructura de la tabla.

El comportamiento original se conserva cuando no se
proporciona dicho parámetro.

Se reutilizan las funciones de descubrimiento de carreras,
categorías, fechas y distancias desarrolladas en O3.

No se modifica el alcance de seis carreras de la parte
obligatoria.

##### Funcionamiento

1. Descubrimiento de las siete carreras de 2026.
2. Extracción de las fechas y distancias oficiales.
3. Localización de la categoría absoluta de Novo Mesoiro.
4. Descarga paginada de sus resultados.
5. Descubrimiento de la clasificación individual oficial.
6. Extracción paginada de la clasificación completa.
7. Generación y validación de los CSV.

Se mantienen el User-Agent identificativo, la pausa de
1,5 segundos, el timeout de 20 segundos y la caché local.

##### Incidencia detectada durante la descarga

La web presenta tres variantes para la cabecera que
representa el número de pruebas:

- `desempate1`
- `Nº Pruebas`
- `Nº carreras`

Esta inconsistencia provocó inicialmente un error en la
tercera página de la clasificación.

Se resolvió mediante un diccionario de equivalencias
que permite interpretar las tres variantes sin alterar
los valores originales.

Se incorporaron pruebas automatizadas específicas para
evitar regresiones relacionadas con este comportamiento.

##### Ejecución

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m src.descarga.clasificacion
```

##### Contrato de datos

Los HTML de resultados y clasificación oficial se almacenan en:

`datos/raw/clasificacion/`

Las fichas informativas de las carreras reutilizan la
caché existente en `datos/raw/`.

Los CSV se generan en:

`datos/interim/clasificacion/`

| Archivo | Columnas |
|---|---|
| clasificacion_raw.csv | puesto, nome, apelidos, puntos, num_probas, p_sexo, p_categoria |
| carreira_07_raw.csv | puesto, dorsal, nome, apelidos, p_sexo, p_categoria, tempo |
| carreiras_raw.csv | orde, nome, fecha, distancia_m |

Todos los CSV utilizan codificación UTF-8 y separador coma.

Se conservan los valores originales de la web, incluidos
los números representados mediante coma decimal.

##### Resultados obtenidos

| Fuente | Páginas de resultados | Registros |
|---|---:|---:|
| Novo Mesoiro 2026 | 23 | 556 |
| Clasificación oficial | 21 | 515 |
| Metadatos de las carreras | - | 7 |

Se han procesado 44 páginas de resultados y clasificación.

La clasificación oficial presenta cero filas
completamente duplicadas.

Con la incorporación de Novo Mesoiro, las siete carreras
absolutas de 2026 suman 5946 participaciones.

##### Metadatos de la edición completa

| Carrera | Fecha | Distancia (m) |
|---|---|---:|
| Torre de Hércules | 14/03/2026 | 6625 |
| Matogrande - Xuxán | 12/04/2026 | 6540 |
| San Pedro de Visma | 10/05/2026 | 6395 |
| Os Rosales | 31/05/2026 | 5935 |
| Volta a Oza | 13/09/2026 | 6250 |
| Ventorrillo | 25/10/2026 | 5850 |
| Novo Mesoiro | 22/11/2026 | 5215 |

##### Pruebas y validación

Se incorporan siete nuevas pruebas automatizadas en
`tests/test_clasificacion.py`.

Estas pruebas comprueban:

- Reconocimiento de la cabecera Nº Pruebas.
- Reconocimiento de la cabecera desempate1.
- Equivalencia entre las variantes.
- Detección de cabeceras incorrectas.
- Detección de filas incompletas.
- Conservación del contrato de datos.
- Descarga paginada completa desde caché.

Se han superado las 37 pruebas automatizadas de descarga:

- Descarga original: 8 pruebas.
- Meteorología: 8 pruebas.
- San Silvestre: 6 pruebas.
- Edición anterior: 8 pruebas.
- Clasificación oficial: 7 pruebas.

Adicionalmente, se regeneraron los tres CSV reales en
un directorio temporal, obteniendo archivos idénticos
byte a byte a los originales.

Se bloquearon todas las peticiones HTTP durante la prueba
y se comprobó que los archivos originales permanecían
intactos.

##### Protección de datos

Los HTML y CSV con datos personales permanecen en el
entorno local y están excluidos mediante `.gitignore`.

Las pruebas automatizadas utilizan datos ficticios.

##### Limitaciones

La clasificación oficial contiene categorías que pueden
no corresponder al alcance de las carreras absolutas
descargadas.

La comparación posterior deberá considerar únicamente
categorías equivalentes y aplicar los criterios de
puntuación y desempate del reglamento oficial.

La equivalencia de `desempate1` con el número de pruebas
se apoya en las cabeceras observadas y deberá contrastarse
durante la integración.

La fase de descarga conserva los resultados publicados.
El cálculo de puntuaciones, la identificación de personas
y la comparación con la clasificación oficial corresponden
a las fases posteriores de integración y análisis.

#### Limpeza e calidade de datos

##### Funcionamento

O módulo `src/limpeza/` procesa os datos en bruto da clasificación individual oficial e da sétima proba do circuíto (`datos/interim/clasificacion/`) xerando os ficheiros limpos en `datos/external/clasificacion/` segundo o Contrato de Datos, sen modificar o conxunto de seis carreiras da parte obrigatoria:

- **Clasificación oficial (`limpar_clasificacion()`)**: Normalización de `nome` e `apelidos` a maiúsculas sen tildes, conversión de coma decimal a punto para tipar `puntos` como `float64` e `num_probas` como `Int64`, desagregación de `p_sexo` (`M-1`) e `p_categoria` (`SUB14M-1`) e eliminación de duplicados estritos sobre os 515 rexistros.
- **Novo Mesoiro 2026 (`carreira_07_clean.csv`)**: Reutilización de `limpar_carreira()` sobre as 556 participacións da sétima proba, validando os tempos dentro dos limiares establecidos e normalizando o rexistro sen categoría (`"NO"` $\rightarrow$ `"SEN CATEGORIA"`).
- **Metadatos das 7 probas de 2026 (`clasificacion/carreiras_clean.csv`)**: Reutilización de `limpar_carreiras_2025()` para tipar `orde` e `distancia_m` a `Int64`, normalizar `nome` e estandarizar `fecha` a `dd/mm/yyyy`.

##### Contrato de datos de saída

Arquivos xerados en `datos/external/clasificacion/`:

| Arquivo | Columnas e tipos (`dtype`) |
| :--- | :--- |
| `clasificacion_clean.csv` | `p_absoluto` (`Int64`), `nome` (`string`), `apelidos` (`string`), `puntos` (`float64`), `num_probas` (`Int64`), `sexo` (`string`), `p_sexo` (`Int64`), `categoria` (`string`), `p_categoria` (`Int64`) |
| `carreira_07_clean.csv` | `p_absoluto` (`Int64`), `dorsal` (`string`), `nome` (`string`), `apelidos` (`string`), `sexo` (`string`), `p_sexo` (`Int64`), `categoria` (`string`), `p_categoria` (`Int64`), `tempo` (`float64`) |
| `carreiras_clean.csv` | `orde` (`Int64`), `nome` (`string`), `fecha` (`string`), `distancia_m` (`Int64`) |

##### Validación

Os 3 ficheiros xerados (515 persoas clasificadas, 556 participacións en Novo Mesoiro 2026 e 7 metadatos completos de 2026) superaron a auditoría automática de esquema, tipos e normalización (`auditar_taboa_clean` en `notebooks/02_calidade_e_limpeza.ipynb`), completando os **22 ficheiros limpos** do proxecto sen erros.

#### Integración

- **Cálculo segundo o regulamento oficial**: Únense as 7 probas de 2026 (incluíndo Novo Mesoiro, con 5.946 participacións totais), fíltranse os corredores inscritos no circuíto (`inscritos_clean.csv`) e calcúlase a puntuación por proba segundo o posto entre inscritos, seleccionando as persoas cun mínimo de **5 probas completadas** e sumando os seus **5 mellores resultados** (menor puntuación).
- **Homoxeneización da clave `persoa`**: Como `clasificacion_clean.csv` non inclúe dorsal, ambas táboas pseudonimízanse polo nome completo normalizado (`NOME_<nome> <apelidos>`) con HMAC-SHA256 para permitir o cruzamento directo persoa a persoa na fase de análise.
- **Saídas en `datos/clean/`**:
  - `clasificacion_oficial.csv`: **515 filas** coas columnas `persoa, p_absoluto, sexo, p_sexo, categoria, p_categoria, puntos, num_probas`.
  - `clasificacion_calculada.csv`: **`[ENCHER: número de clasificados calculados]` filas** coas columnas `persoa, p_absoluto, sexo, p_sexo, categoria, p_categoria, puntos, num_probas, distancia_total_m`.

#### Análise

A análise da comparación entre as dúas clasificacións pódese atopar no notebook `analise_clasificacion`, onde se realiza unha comparación persoa a persoa entre a clasificación que calculamos e a xeral, e se mostran e analizan as discrepancias entre ambas.

---

## 5. Entregas por destinatario (`output/`)

| Destinatario | Arquivo(s) en `output/` | Datos que contén | Técnicas aplicadas e xustificación |
| :--- | :--- | :--- | :--- |
| **Nota de prensa ou web municipal** | `output/prensa_participacion.csv` | Táboa agrupada por `carreira`, `sexo` e `categoria` co reconto total de `participantes`. | **Agregación completa**: elimina calquera dato individual; só publica cifras estatísticas agregadas sen risco de identificación. |
| **Equipo de investigación sobre rendemento deportivo** | `output/investigacion_rendemento.csv` | Datos fila a fila con `persoa`, `carreira`, `tipo`, `sexo`, `grupo_idade` e `tempo`. | **Pseudonimización (HMAC-SHA256) + Xeneralización ($k$-anonimato)**: agrúpase `categoria` en 4 grandes bloques (`SUB20-23`, `SENIOR`, `MASTER_1_2`, `MASTER_3_PLUS_ESP`) e exclúense os 3 rexistros sen sexo (`SIN DATOS DEL DORSAL`), acadando un valor de **$k \ge 10$** sobre os cuasi-identificadores (`carreira`, `sexo`, `grupo_idade`). |
| **Organización do circuíto** | `output/organizacion_participacions.csv` | Identificación administrativa básica: `dorsal`, `nome`, `apelidos`, `carreira` e `tipo`. | **Minimización de datos**: inclúe só os campos imprescindibles para xestionar as participacións, omitindo tempos e clasificacións. Ao conter datos persoais, está excluído do repositorio mediante `.gitignore` e non pode ser cedido a terceiros conforme ao artigo 13 do regulamento. |

---

## 6. Presentación

A presentación en PDF utilizada na defensa oral do proxecto está dispoñible no cartafol do repositorio:

- [Presentación do proxecto (`presentacion/`)](presentacion/) *(subir o ficheiro `.pdf` definitivo a este cartafol)*

---

## 7. Reparto do traballo e colaboración en GitHub

O traballo organizouse mediante issues asignadas, ramas por tarefa (`issue-n`) e Pull Requests revisadas por outro membro do equipo antes de integrarse na rama `main` protexida:

| Membro do equipo | Fase principal | Tarefas realizadas | Issues e Pull Requests |
| :--- | :--- | :--- | :--- |
| **Marta** | Descarga (`src/descarga/`) | Scraping paxinado, caché en bytes, `robots.txt` e legalidade, descarga de O1–O4 e 37 probas unitarias | [Issues pechadas](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/issues?q=is%3Aissue+state%3Aclosed+assignee%3Amma-wirtz) · [Pull Requests](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/pulls?q=is%3Apr+state%3Aclosed+author%3Amma-wirtz) |
| **Aroa** | Limpeza (`src/limpeza/`, `02_calidade_e_limpeza.ipynb`) | Perfilado, normalización, auditoría dos 22 ficheiros limpos (parte base + O1–O4) e informe de calidade | [Issues pechadas](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/issues?q=is%3Aissue+state%3Aclosed+assignee%3Aaroat-iabd) · [Pull Requests](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/pulls?q=is%3Apr+state%3Aclosed+author%3Aaroat-iabd) |
| **Nico** | Integración (`src/integracion/`) | Unión de carreiras, ligazón de persoas, pseudonimización HMAC-SHA256, integración de O1–O4 e entregas `output/` | [Issues pechadas](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/issues?q=is%3Aissue+state%3Aclosed+assignee%3Anicolasjimenezfdwirtz2627-ai) · [Pull Requests](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/pulls?q=is%3Apr+state%3Aclosed+author%3Anicolasjimenezfdwirtz2627-ai) |
| **Mel** | Análise (`notebooks/analise.ipynb`) | Resposta ás preguntas de participación e rendemento, gráficas, interpretación e análise das partes opcionais O1–O4 | [Issues pechadas](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/issues?q=is%3Aissue+state%3Aclosed+assignee%3AMelVarela) · [Pull Requests](https://github.com/nicolasjimenezfdwirtz2627-ai/scrapping-coruna-corre/pulls?q=is%3Apr+state%3Aclosed+author%3AMelVarela) |

---

## 8. Uso de IA

### Fase 1. Descarga (Marta)

Durante el desarrollo de la fase de descarga se ha utilizado ChatGPT como herramienta de apoyo para comprender el funcionamiento del scraping, organizar la estructura del código, desarrollar y revisar funciones, resolver dudas técnicas y preparar las pruebas y la documentación.

Las funciones se han ejecutado y comprobado progresivamente en el entorno local, verificando los resultados obtenidos y su adecuación a los requisitos del proyecto.

No se han compartido nombres, apellidos ni registros personales reales con la herramienta de inteligencia artificial. Las pruebas automatizadas se han realizado utilizando datos ficticios.

En la parte opcional de meteorología se ha utilizado ChatGPT como apoyo para comprender la estructura de la API de MeteoGalicia, reutilizar el código de descarga existente, desarrollar las funciones de extracción y preparar las pruebas automatizadas.

Las respuestas de la API se han comprobado mediante Postman y Python, verificando los resultados reales, el cumplimiento del contrato de datos y la reproducibilidad del proceso mediante la caché local.

En la parte opcional de San Silvestre se ha utilizado ChatGPT como apoyo para analizar la estructura de la web, refactorizar el motor de descarga, reutilizar funciones existentes y diseñar las pruebas automatizadas.

Se han revisado y corregido los errores detectados durante el desarrollo y se ha comprobado la retrocompatibilidad con los datos originales de Coruña Corre.

La extracción real, las pruebas unitarias y las comprobaciones de reproducibilidad se han ejecutado y verificado en el entorno local. No se han compartido datos personales con el asistente de IA.

En la parte opcional de edición anterior (O3), se utilizó
inteligencia artificial como herramienta de apoyo para
planificar la refactorización de las funciones existentes,
comprender las expresiones regulares utilizadas en la extracción
de metadatos, detectar errores, diseñar pruebas automatizadas
y revisar la documentación.

La implementación, ejecución de las descargas, comprobación
de los resultados reales y validación de la reproducibilidad
se realizaron en el entorno local de desarrollo.

En la parte opcional de clasificación oficial (O4), se
utilizó inteligencia artificial como apoyo para revisar
el reglamento, diseñar la reutilización del motor de
descarga, diagnosticar las inconsistencias de las cabeceras
HTML, elaborar pruebas automatizadas y revisar la
documentación.

La ejecución de las descargas, la inspección de las
respuestas reales y las pruebas de reproducibilidad
se realizaron en el entorno local de desarrollo.
No se compartieron datos personales con el asistente de IA.

### Fase 2. Calidade e Limpeza (Aroa)

Durante o desenvolvemento da fase de limpeza e auditoría (parte base e partes opcionais O1–O4) empregouse un asistente de intelixencia artificial, Gemini como apoio puntual de programación para:

* Deseñar e depurar as expresións regulares de desagregación das columnas mesturadas (``p_sexo`` e ``p_categoria``) e as funcións puras de normalización textual (`NFD`), temporal e meteorolóxica.

* Estruturar as funcións de perfilado previo e auditoría automática de esquemas, tipos (``dtypes``) e cumprimento do Contrato de Datos no notebook ``02_calidade_e_limpeza.ipynb``.

* Redactar probas unitarias en ``tests/test_limpeza.py`` con datos ficticios e revisar a documentación técnica do informe de calidade.

### Fase 3. Integración e Protección de Datos (Nico)

Durante o desenvolvemento da fase de integración (`src/integracion/integrar.py`), pseudonimización, xeración de entregas por destinatario e integración das partes opcionais (O1–O4) utilizouse Gemini como asistente de apoio técnico para:

* Estructurar os cruzamentos en `pandas` (`pd.merge` con validacións `1:1` e `m:1`), depurar tipos anulables (`Int64`) e verificar o cálculo de métricas derivadas como `ritmo_s_km` e `estado_ligazon`.
* Validar a implementación da pseudonimización mediante `HMAC-SHA256` e o cálculo de $k$-anonimato no ficheiro de investigación.
* Revisar a coherencia co Contrato de Datos e redactar a documentación técnica da fase de integración.

Todo o código foi executado e verificado localmente sobre os datos do proxecto comprobando os totais de filas e a ausencia de casos dubidosos. Non se compartiron datos persoais reais coa ferramenta de IA.

### Fase 4. Análise (Mel)

Non se utilizaron ferramentas de Intelixencia Artificial xenerativa para a realización do código dos notebooks de análise, nin para o análise das diversas gráficas, visualizacións e dos datos obtidos.
