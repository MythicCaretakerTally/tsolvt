# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import pytest

from deribit_client import DeribitAPIError, DeribitClient


def test_invalid_api_response_is_explicit():
    class Response:
        status_code = 200
        text = "bad"
        def raise_for_status(self): pass
        def json(self): raise ValueError("invalid")
    class Session:
        def get(self, *args, **kwargs): return Response()
    client = DeribitClient(session=Session())
    with pytest.raises(DeribitAPIError, match="não-JSON"):
        client.get("public/ticker")
