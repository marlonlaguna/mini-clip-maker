"""El parser y el worker de voz pueden importar utilidades sin cargar el renderer."""


def generar_stick_scenes(*args, **kwargs):
    from .generar_stick import generar_stick_scenes as generar

    return generar(*args, **kwargs)

__all__ = ["generar_stick_scenes"]
