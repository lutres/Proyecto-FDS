"""Excepciones tipadas de dominio y contrato HTTP."""

from typing import Optional


class AppError(Exception):
    """Excepción controlada del dominio que se traduce al contrato JSON {codigo, mensaje, revisionActual?}."""

    def __init__(
        self,
        status_code: int,
        codigo: str,
        mensaje: str,
        revision_actual: Optional[int] = None,
        headers: Optional[dict[str, str]] = None,
    ) -> None:
        super().__init__(mensaje)
        self.status_code = status_code
        self.codigo = codigo
        self.mensaje = mensaje
        self.revision_actual = revision_actual
        self.headers = headers
