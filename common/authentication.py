from rest_framework.authentication import SessionAuthentication


class CsrfExemptSessionAuthentication(SessionAuthentication):
    """La API usa tokens; el cookie de sesión no debe exigir CSRF.

    El admin web (/admin/) mantiene la protección CSRF de Django intacta.
    """

    def enforce_csrf(self, request):
        return None
