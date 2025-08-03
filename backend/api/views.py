import logging
from urllib.parse import urlparse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .gradio_helpers import get_space_details
from gradio_client import Client

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class GradioView(APIView):
    def get(self, request, *args, **kwargs):
        space_id = request.query_params.get('space_id')
        logging.info(f"Received request for space_id: {space_id}")

        if not space_id:
            logging.warning("space_id parameter is missing")
            return Response({"error": "space_id is required"}, status=status.HTTP_400_BAD_REQUEST)

        # Check if the space_id is a full URL and extract the identifier
        if space_id.startswith('http'):
            try:
                parsed_url = urlparse(space_id)
                path_parts = parsed_url.path.strip('/').split('/')
                # Expected path: /spaces/user/repo -> we want "user/repo"
                if len(path_parts) >= 2 and path_parts[0] == 'spaces':
                    extracted_id = f"{path_parts[1]}/{path_parts[2]}"
                    logging.info(f"Extracted space_id '{extracted_id}' from URL '{space_id}'")
                    space_id = extracted_id
            except Exception as e:
                logging.error(f"Failed to parse space_id from URL '{space_id}': {e}")
                return Response({"error": "Invalid Hugging Face Space URL provided."}, status=status.HTTP_400_BAD_REQUEST)


        try:
            logging.info(f"Fetching details for space: {space_id}")
            details = get_space_details(space_id)
            logging.info(f"Successfully fetched details for space: {space_id}")
            return Response(details)

        except Exception as e:
            error_str = str(e)
            logging.error(f"An error occurred while processing space '{space_id}': {error_str}", exc_info=True)
            
            if "argument of type 'bool' is not iterable" in error_str or "Could not fetch config" in error_str:
                error_message = "The remote Hugging Face space is either invalid or has an incompatible API configuration. Please try a different space."
                logging.warning(f"Incompatible API for space '{space_id}': {error_message}")
                return Response({"error": error_message}, status=status.HTTP_502_BAD_GATEWAY)
            
            return Response({"error": error_str}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PredictView(APIView):
    def post(self, request, *args, **kwargs):
        space_id = request.data.get('space_id')
        api_name = request.data.get('api_name')
        inputs = request.data.get('inputs', [])

        logging.info(f"Received prediction request for space_id: {space_id}, api_name: {api_name}")
        logging.info(f"Inputs received: {inputs}")

        if not all([space_id, api_name]):
            logging.warning("Missing space_id or api_name in prediction request")
            return Response({"error": "space_id and api_name are required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            logging.info(f"Initializing Gradio client for space: {space_id}")
            client = Client(space_id)
            logging.info(f"Client initialized. Sending prediction to api_name: {api_name}")
            
            result = client.predict(*inputs, api_name=api_name)
            
            logging.info(f"Prediction successful. Result: {result}")
            return Response({"result": result})
        except Exception as e:
            logging.error(f"Prediction failed for space '{space_id}' with api_name '{api_name}': {str(e)}", exc_info=True)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
