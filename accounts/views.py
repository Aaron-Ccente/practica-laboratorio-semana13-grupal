from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from common.throttles import BurstThrottle
from .serializers import RegistroSerializer


class RegistroView(APIView):
    """POST /api/auth/registro/ - alta de estudiante o cliente."""

    permission_classes = [AllowAny]
    throttle_classes = [BurstThrottle]

    @extend_schema(tags=["Autenticación"], request=RegistroSerializer,
                   responses={201: RegistroSerializer})
    def post(self, request):
        serializador = RegistroSerializer(data=request.data)
        serializador.is_valid(raise_exception=True)
        serializador.save()
        return Response(serializador.data, status=status.HTTP_201_CREATED)
