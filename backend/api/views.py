import logging
import uuid
from urllib.parse import urlparse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .gradio_helpers import get_space_details
from gradio_client import Client

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# In-memory storage for job objects and clients.
# NOTE: This is not suitable for production with multiple server processes (workers).
# A shared cache like Redis would be needed for a scalable solution.
JOBS = {}
CLIENT_CACHE = {}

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
            # Check cache for an existing client
            if space_id in CLIENT_CACHE:
                logging.info(f"Reusing existing Gradio client for space: {space_id}")
                client = CLIENT_CACHE[space_id]
            else:
                logging.info(f"Initializing new Gradio client for space: {space_id}")
                client = Client(space_id)
                CLIENT_CACHE[space_id] = client
                logging.info(f"New client for {space_id} cached.")
            
            # Use submit for non-blocking execution
            job = client.submit(*inputs, api_name=api_name)
            job_id = str(uuid.uuid4())
            JOBS[job_id] = job
            
            logging.info(f"Job submitted with ID: {job_id} for space: {space_id}")
            return Response({"job_id": job_id}, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            logging.error(f"Prediction failed for space '{space_id}' with api_name '{api_name}': {str(e)}", exc_info=True)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ResultView(APIView):
    def get(self, request, job_id, *args, **kwargs):
        logging.info(f"Received result request for job_id: {job_id}")
        job = JOBS.get(job_id)

        if job is None:
            logging.warning(f"Job with ID {job_id} not found.")
            return Response(
                {"error": "Job not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            job_status = job.status()
            # `.code` is an enum; lowercase its name for easy comparison
            status_name = job_status.code.name.lower()
            logging.info(f"Job {job_id} status code: {status_name}")

            # Terminal “success” states
            if status_name in ("completed", "ok"):
                result = job.result()
                logging.info(f"Job {job_id} completed. Result: {result}")
                JOBS.pop(job_id, None)
                return Response(
                    {"status": "completed", "result": result},
                    status=status.HTTP_200_OK
                )

            # Terminal “failure” states
            elif status_name in ("failed", "error"):
                error_message = job_status.message or "Unknown error"
                logging.error(f"Job {job_id} failed: {error_message}")
                JOBS.pop(job_id, None)
                return Response(
                    {"status": "error", "error": error_message},
                    status=status.HTTP_200_OK
                )

            # Terminal “cancelled” state
            elif status_name in ("cancelled", "canceled"):
                logging.info(f"Job {job_id} was cancelled.")
                JOBS.pop(job_id, None)
                return Response(
                    {"status": "cancelled"},
                    status=status.HTTP_200_OK
                )

            # Everything else → still in progress, but include the raw code name
            else:
                logging.debug(f"Job {job_id} still processing (state={status_name}).")
                return Response(
                    {"status": "processing", "detail": status_name},
                    status=status.HTTP_200_OK
                )

        except Exception as e:
            logging.error(
                f"Error checking status for job {job_id}: {e}",
                exc_info=True
            )
            JOBS.pop(job_id, None)
            return Response(
                {"status": "error", "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )