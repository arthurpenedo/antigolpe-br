"""antigolpe-br: detector explicável de golpes em mensagens (WhatsApp, SMS, e-mail)."""

from .detector import Resultado, analisar

__all__ = ["Resultado", "analisar"]
__version__ = "1.0.0"
