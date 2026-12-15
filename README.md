# fdf-to-txt

> **[English](#english)** | **[Español](#español)**

---

## English

A lightweight, zero-dependency Windows CLI toolkit to convert Adobe Acrobat comment exports (.fdf) into clean, readable plain text (.txt) grouped by page—and pack plain-text notes back into Acrobat-compatible .fdf files.

### Why this project exists

Many students and researchers use Adobe Acrobat to annotate lecture slides and PDFs while studying. However, exporting your own study notes as clean plain text—to read them outside Acrobat, share them with classmates, or feed them as clean context to an AI assistant (which as I just tested, Gemini cannot read sticky notes even if told to, it doesn't see them, it can only see inserted text in the slides)—is not supported out of the box.

Instead, Acrobat pushes users toward paid subscriptions and locks annotations inside its ecosystem: clicking **`Export All To Data File...`** in the Comments panel forces you to export an `.fdf` (*Forms Data Format*) file packed with raw PDF object syntax, XML/XFA wrappers, bounding-box coordinates, and redundant popup objects. That structural noise more than doubles the file size (for instance, a **`173 KB`** `.fdf` export shrinks down to **`71.1 KB`** of pure text—cutting **~59%** of useless tokens and clutter) and makes the file painful to read.

**fdf-to-txt** strips away all FDF overhead (fdf2txt) so you can read, edit, or enrich your notes in plain text, and lets you convert them back into an importable .fdf file (txt2fdf) to re-import into Adobe Acrobat.

### Features

- **Zero external dependencies:** Uses only the Python 3 standard library.
- **Bidirectional conversion (fdf2txt & txt2fdf):** Extract .fdf comments into clean .txt files, and serialize .txt notes back into ISO 32000-1 FDF 1.2 streams ready to import in Acrobat.
- **Full PDF string decoding & encoding:** Handles nested parentheses, octal escapes, line continuations, `PDFDocEncoding`, and UTF-16BE encoded strings (accents, typographic dashes, symbols, emojis).
- **Clean chronological grouping:** Sorts annotations by page number (1-indexed, matching Acrobat's UI) and preserves author, timestamp, and annotation type metadata.
- **Native Windows CLI integration:** Includes `.bat` wrappers (with automatic Python detection) and a one-click `PATH` installer.

### Requirements

- Windows 10 / 11
- [Python 3.10+](https://www.python.org/downloads/)

### Installation

1. Clone or download this repository to a permanent folder (e.g., `C:\Tools\fdf-to-txt`):
   ```cmd
   git clone https://github.com/guillermogbdev/fdf-to-txt.git
   ```
2. Run **`install.bat`** (double-click or run from Command Prompt) to register both fdf2txt and txt2fdf in your User`PATH` *(note: if you move the folder later, run `install.bat` again)*.
3. Open a new terminal window (`cmd`, PowerShell, or Windows Terminal).

### Usage

#### 1. Extract `.fdf` to `.txt` (`fdf2txt`)

In Adobe Acrobat Reader/Pro, open the **Comments** panel -> click the options menu (`...`) -> select **`Export All To Data File...`** to save your `.fdf` file, then run:

```cmd
fdf2txt annotations.fdf
```

This creates `annotations.txt` in your current working directory. You can also specify a custom output path:

```cmd
fdf2txt annotations.fdf notes_summary.txt
```

#### 2. Pack `.txt` back into `.fdf` (`txt2fdf`)

To turn a plain-text comment file back into an `.fdf` that you can import into Acrobat (**Comments** panel -> `...` -> **`Import Data File...`**):

```cmd
txt2fdf notes_summary.txt
```

This generates `notes_summary.fdf` in your current working directory (automatically linking the metadata of a matching `.pdf` if present in the same folder, this is not necessary for the latter import to work well). You can also specify a custom output path or target PDF filename:

```cmd
txt2fdf notes_summary.txt updated_annotations.fdf --pdf lecture_slides.pdf
```

#### Plain-Text Format Example

```text
========== Page 1 ==========

[Guillermo - 15/12/2026 14:30] (Sticky Note)
Key definition for the upcoming section.

[Guillermo - 15/12/2026 14:32] (Comment on Text)
Review the boundary conditions on this formula.
```
> **Note on re-importing (`Import Data File...`):** Adobe Acrobat appends imported FDF annotations to the PDF rather than replacing existing ones by ID. If you want to replace existing comments instead of stacking duplicates, you must delete the previous comments before importing: select the first comment in the **Comments** panel, scroll to the last one, hold **`Shift`** and click it, then press **`Delete`**. Finally, run **`Import Data File...`** to import the updated annotations.
---

## Español

Una herramienta CLI ligera para Windows y sin dependencias externas que convierte las exportaciones de comentarios de Adobe Acrobat (`.fdf`) en archivos de texto plano limpios y legibles (`.txt`), ordenados por página, y permite volver a empaquetar apuntes en texto plano a formato `.fdf` compatible con Acrobat.

### Por qué existe este proyecto

Muchos estudiantes utilizamos Adobe Acrobat para tomar apuntes y hacer anotaciones sobre diapositivas y documentos PDF mientras estudiamos. Sin embargo, algo tan básico como descargar tus propios comentarios en texto plano —para leerlos fuera del programa, enviárselos a un compañero o pasárselos a una Inteligencia Artificial como material limpio sobre el que trabajar  (sobre esto, he comprobado que Gemini no puede leer burbujas flotantes aunque se lo pidas, no ve el texto de la capa de comentarios, solo ve el texto insertado sobre las diapositivas)— no tiene soporte de forma nativa.

Adobe prioriza sus suscripciones de pago y busca retener al usuario dentro de su ecosistema: al intentar exportar desde el panel de comentarios mediante **`Export All To Data File...`**, te obliga a generar un archivo `.fdf` (*Forms Data Format*) plagado de sintaxis interna de objetos PDF, etiquetas XML/XFA, coordenadas de pantalla y objetos duplicados (`Popup`). Todo ese ruido hace que el archivo ocupe más del doble (por ejemplo, un `.fdf` de **`173 KB`** se queda en **`71.1 KB`** de texto limpio, eliminando casi un **60%** de basura y tokens innecesarios) y resulte ilegible.

**`fdf-to-txt`** elimina toda esa sobrecarga (`fdf2txt`) para extraer únicamente tus anotaciones reales, y permite realizar el camino inverso (`txt2fdf`) para volver a importar tus notas en Adobe Acrobat.

### Características

* **Sin dependencias externas:** Utiliza únicamente la biblioteca estándar de Python 3.
* **Conversión bidireccional (`fdf2txt` y `txt2fdf`):** Extrae comentarios de `.fdf` a `.txt` limpio y vuelve a serializar archivos `.txt` a flujos FDF 1.2 (ISO 32000-1) listos para importar en Acrobat.
* **Decodificación y codificación completa de cadenas PDF:** Soporta paréntesis anidados, escapes octales, saltos de línea continuados, `PDFDocEncoding` y texto codificado en UTF-16BE (tildes, rayas tipográficas, símbolos y emojis).
* **Agrupación limpia por página:** Ordena las anotaciones cronológicamente por número de página (ajustado a base 1, coincidiendo exactamente con el visor de Acrobat) conservando autor, fecha y tipo de comentario.
* **Integración nativa en Windows:** Incluye ejecutables `.bat` (con detección automática de Python) y un instalador en un clic para añadir ambos comandos al `PATH` del usuario.

### Requisitos

* Windows 10 / 11
* [Python 3.10+](https://www.python.org/downloads/)

### Instalación

1. Clona o descarga este repositorio en una carpeta fija (por ejemplo, `C:\Tools\fdf-to-txt`):
   ```cmd
   git clone https://github.com/guillermogbdev/fdf-to-txt.git
   ```
2. Ejecuta **`install.bat`** (doble clic o desde la terminal) para añadir tanto `fdf2txt` como `txt2fdf` a tu `PATH` de usuario *(nota: si mueves la carpeta de sitio más adelante, vuelve a ejecutar `install.bat`)*.
3. Abre una ventana nueva de terminal (`cmd`, PowerShell o Windows Terminal).

### Uso

#### 1. Extraer de `.fdf` a `.txt` (`fdf2txt`)

En Adobe Acrobat Reader/Pro, abre el panel de **Comentarios** -> pulsa el menú de opciones (`...`) -> selecciona **`Export All To Data File...`** para guardar el `.fdf`, y ejecuta:

```cmd
fdf2txt anotaciones.fdf
```

Esto generará `anotaciones.txt` en la carpeta en la que te encuentres situado. También puedes indicar una ruta o nombre de salida personalizado:

```cmd
fdf2txt anotaciones.fdf resumen_tema.txt
```

#### 2. Convertir de `.txt` a `.fdf` (`txt2fdf`)

Para volver a transformar un archivo `.txt` de comentarios en un `.fdf` importable desde Acrobat (panel de **Comentarios** -> `...` -> **`Import Data File...`**):

```cmd
txt2fdf resumen_tema.txt
```

Esto generará `resumen_tema.fdf` en tu directorio actual (vinculando automáticamente los metadatos al `.pdf` homónimo si existe en la misma carpeta, esto no es necesario para que funcione bien el importe luego). También puedes indicar una ruta de salida o el nombre del PDF destino:

```cmd
txt2fdf resumen_tema.txt notas_actualizadas.fdf --pdf diapositivas_tema.pdf
```

#### Ejemplo de formato en texto plano

```text
========== Page 1 ==========

[Guillermo - 15/12/2026 14:30] (Sticky Note)
Definición clave para el siguiente apartado.

[Guillermo - 15/12/2026 14:32] (Comment on Text)
Repasar las condiciones de contorno de esta fórmula.
```
> **Nótese que al reimportar (`Import Data File...`):** Adobe Acrobat añade las anotaciones del `.fdf` sobre las ya existentes en lugar de sustituirlas por identificador. Si quieres reemplazar los comentarios anteriores en lugar de acumular duplicados, debes eliminarlos antes de importar: haz clic en el primer comentario del panel de **Comentarios**, baja hasta el último, mantén **`Mayús` (`Shift`)** y haz clic en él; después pulsa **`Supr`**. Finalmente, ejecuta **`Import Data File...`** para importar las anotaciones actualizadas.
---

## License / Licencia

MIT
