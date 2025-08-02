from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .gradio_helpers import get_space_details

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
            
            # Handle the specific, known error from the gradio_client library
            if "argument of type 'bool' is not iterable" in error_str:
                error_message = "The remote Hugging Face space has an incompatible API configuration. Please try a different space."
                return Response({"error": error_message}, status=status.HTTP_502_BAD_GATEWAY)
            
            # Handle other exceptions from our helper
            return Response({"error": error_str}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
