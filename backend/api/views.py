import logging
import uuid
import os
import shutil
from urllib.parse import urlparse
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .gradio_helpers import get_space_details
from gradio_client import Client, exceptions

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

JOBS = {}
CLIENT_CACHE = {}

class FileUploadView(APIView):
    def post(self, request, *args, **kwargs):
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({"error": "File not provided"}, status=status.HTTP_400_BAD_REQUEST)
        fs = FileSystemStorage()
        filename = fs.save(file_obj.name, file_obj)
        file_path = fs.path(filename)
        return Response({"path": file_path}, status=status.HTTP_201_CREATED)

class GradioView(APIView):
    def get(self, request, *args, **kwargs):
        space_id = request.query_params.get('space_id')
        logging.info(f"Received request for space_id: {space_id}")
        if not space_id:
            logging.warning("space_id parameter is missing")
            return Response({"error": "space_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        if space_id.startswith('http'):
            try:
                parsed_url = urlparse(space_id)
                path_parts = parsed_url.path.strip('/').split('/')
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
            if space_id in CLIENT_CACHE:
                logging.info(f"Reusing existing Gradio client for space: {space_id}")
                client = CLIENT_CACHE[space_id]
            else:
                logging.info(f"Initializing new Gradio client for space: {space_id}")
                client = Client(space_id)
                CLIENT_CACHE[space_id] = client
                logging.info(f"New client for {space_id} cached.")
            job = client.submit(*inputs, api_name=api_name)
            job_id = str(uuid.uuid4())
            JOBS[job_id] = job
            logging.info(f"Job submitted with ID: {job_id} for space: {space_id}")
            return Response({"job_id": job_id}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            logging.error(f"Prediction failed for space '{space_id}' with api_name '{api_name}': {str(e)}", exc_info=True)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ResultView(APIView):
    def _process_result(self, result, request):
        if isinstance(result, list):
            return [self._process_result(item, request) for item in result]
        if isinstance(result, str) and os.path.exists(result):
            try:
                unique_filename = str(uuid.uuid4()) + os.path.splitext(result)[1]
                os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
                shutil.copy(result, os.path.join(settings.MEDIA_ROOT, unique_filename))
                url = request.build_absolute_uri(os.path.join(settings.MEDIA_URL, unique_filename))
                logging.info(f"Converted file path '{result}' to public URL '{url}'")
                return url
            except Exception as e:
                logging.error(f"Failed to process file result '{result}': {e}")
                return result
        return result

    def get(self, request, job_id, *args, **kwargs):
        logging.info(f"Received result request for job_id: {job_id}")
        job = JOBS.get(job_id)
        if job is None:
            logging.warning(f"Job with ID {job_id} not found.")
            return Response({"error": "Job not found"}, status=status.HTTP_404_NOT_FOUND)
        try:
            if not job.done():
                status_name = job.status().code.name.lower()
                logging.debug(f"Job {job_id} still processing (state={status_name}).")
                return Response({"status": "processing", "detail": status_name}, status=status.HTTP_200_OK)
            raw_result = job.result()
            logging.info(f"Job {job_id} completed with raw result: {raw_result}")
            final_result = self._process_result(raw_result, request)
            JOBS.pop(job_id, None)
            return Response({"status": "completed", "result": final_result}, status=status.HTTP_200_OK)
        except exceptions.AppError as e:
            logging.error(f"Gradio AppError processing job {job_id}: {e}", exc_info=True)
            JOBS.pop(job_id, None)
            return Response({"status": "error", "error": f"The remote Gradio app encountered a runtime error: {e}"}, status=status.HTTP_502_BAD_GATEWAY)
        except Exception as e:
            logging.error(f"Error processing job {job_id}: {e}", exc_info=True)
            JOBS.pop(job_id, None)
            try:
                status_name = job.status().code.name.lower()
                if status_name in ("cancelled", "canceled"):
                    logging.info(f"Job {job_id} was cancelled.")
                    return Response({"status": "cancelled"}, status=status.HTTP_200_OK)
            except Exception:
                pass
            return Response({"status": "error", "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)