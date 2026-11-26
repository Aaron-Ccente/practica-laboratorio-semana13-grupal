from unittest.mock import patch


class SinThrottlingMixin:
    """Desactiva los límites durante los tests (se prueban por separado)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._parche = patch(
            "common.throttles.ThrottleConRegistro.get_rate",
            return_value="1000000/min",
        )
        cls._parche.start()
        cls.addClassCleanup(cls._parche.stop)
