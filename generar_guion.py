# -*- coding: utf-8 -*-
"""La generación automática de guiones con OpenAI fue desactivada.

Escribe el archivo de guion manualmente o con la herramienta que prefieras;
Mini Clip Maker solo se encarga de producirlo.
"""

def generar_guion(*args, **kwargs):
    raise RuntimeError(
        "La generación por prompt fue desactivada para no depender de OpenAI. "
        "Crea un archivo en guiones/ y usa: py -3.12 main.py --guion titulo archivo.txt"
    )
