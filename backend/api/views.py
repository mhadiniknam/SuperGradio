from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .gradio_helpers import get_space_details
from gradio_client import Client

class GradioView(APIView):
    def get(self, request, *args, **kwargs):
        space_id = request.query_params.get('space_id')
        if not space_id:
            return Response({"error": "space_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            details = get_space_details(space_id)
            return Response(details)

        except Exception as e:
            error_str = str(e)
            print(f"An error occurred while processing space '{space_id}': {error_str}")
            
            if "argument of type 'bool' is not iterable" in error_str:
                error_message = "The remote Hugging Face space has an incompatible API configuration. Please try a different space."
                return Response({"error": error_message}, status=status.HTTP_502_BAD_GATEWAY)
            
            return Response({"error": error_str}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PredictView(APIView):
    def post(self, request, *args, **kwargs):
        space_id = request.data.get('space_id')
        api_name = request.data.get('api_name')
        inputs = request.data.get('inputs', [])

        if not all([space_id, api_name]):
            return Response({"error": "space_id and api_name are required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            client = Client(space_id)
            result = client.predict(*inputs, api_name=api_name)
            # The result from gradio_client is often a tuple, even for single outputs.
            # We'll handle this on the frontend, but for now, we just return it.
            return Response({"result": result})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
