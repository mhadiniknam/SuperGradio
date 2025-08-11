import logging
import uuid
import os
import shutil
import pathlib
from urllib.parse import urlparse
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .gradio_helpers import get_space_details
from gradio_client import Client, exceptions

# In-memory log storage for debugging
BACKEND_LOGS = []

def log_backend_message(message):
    """Adds a message to the in-memory log store."""
    logging.info(message)
    BACKEND_LOGS.append(f"INFO: {message}")

def log_backend_error(message, exc_info=False):
    """Adds an error to the in-memory log store."""
    logging.error(message, exc_info=exc_info)
    BACKEND_LOGS.append(f"ERROR: {message}")


class BackendLogView(APIView):
    """An endpoint to fetch and clear backend logs for debugging."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        logs = BACKEND_LOGS.copy()
        BACKEND_LOGS.clear()
        return Response({"logs": logs})

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

JOBS = {}
CLIENT_CACHE = {}

class FileUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        log_backend_message("FileUploadView: Received file upload request.")
        file_obj = request.FILES.get('file')
        if not file_obj:
            log_backend_error("FileUploadView: No file provided in the request.")
            return Response({"error": "File not provided"}, status=status.HTTP_400_BAD_REQUEST)

        user_id = str(request.user.id)
        log_backend_message(f"FileUploadView: Upload initiated by user_id: {user_id}")
        upload_dir = os.path.join(settings.BASE_DIR, 'uploads', user_id)
        os.makedirs(upload_dir, exist_ok=True)
        
        fs = FileSystemStorage(location=upload_dir)
        filename = fs.save(file_obj.name, file_obj)
        file_path = fs.path(filename)
        
        log_backend_message(f"FileUploadView: File '{filename}' saved to '{file_path}'.")
        return Response({"path": file_path}, status=status.HTTP_201_CREATED)

class GradioView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        log_backend_message("GradioView: Received request to fetch space details.")
        space_id = request.query_params.get('space_id')
        log_backend_message(f"GradioView: Requested space_id: '{space_id}'")
        if not space_id:
            log_backend_error("GradioView: space_id parameter is missing.")
            return Response({"error": "space_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        if space_id.startswith('http'):
            log_backend_message("GradioView: space_id is a URL, attempting to parse.")
            try:
                parsed_url = urlparse(space_id)
                path_parts = parsed_url.path.strip('/').split('/')
                if len(path_parts) >= 2 and path_parts[0] == 'spaces':
                    extracted_id = f"{path_parts[1]}/{path_parts[2]}"
                    log_backend_message(f"GradioView: Extracted space_id '{extracted_id}' from URL.")
                    space_id = extracted_id
            except Exception as e:
                log_backend_error(f"GradioView: Failed to parse URL: {e}")
                return Response({"error": "Invalid Hugging Face Space URL provided."}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            log_backend_message(f"GradioView: Calling get_space_details for '{space_id}'.")
            details = get_space_details(space_id)
            log_backend_message(f"GradioView: Successfully fetched details for '{space_id}'.")
            return Response(details)
        except Exception as e:
            error_str = str(e)
            log_backend_error(f"GradioView: Failed to get space details for '{space_id}'. Error: {error_str}")
            return Response({"error": error_str}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PredictView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        BACKEND_LOGS.clear() # Clear logs for new run
        log_backend_message("PredictView: Received new prediction request.")
        space_id = request.data.get('space_id')
        api_name = request.data.get('api_name')
        inputs = request.data.get('inputs', [])
        log_backend_message(f"PredictView: Space: {space_id}, API: {api_name}, Inputs: {inputs}")

        if not all([space_id, api_name]):
            log_backend_error("PredictView: Missing space_id or api_name.")
            return Response({"error": "space_id and api_name are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            if space_id in CLIENT_CACHE:
                log_backend_message(f"PredictView: Reusing existing Gradio client for space: {space_id}")
                client = CLIENT_CACHE[space_id]
            else:
                log_backend_message(f"PredictView: Initializing new Gradio client for space: {space_id}")
                client = Client(space_id)
                CLIENT_CACHE[space_id] = client
                log_backend_message(f"PredictView: New client for {space_id} cached.")
            
            log_backend_message("PredictView: Submitting job to Gradio client...")
            job = client.submit(*inputs, api_name=api_name)
            job_id = str(uuid.uuid4())
            JOBS[job_id] = {'job': job, 'user': request.user}
            log_backend_message(f"PredictView: Job submitted with temporary ID: {job_id}")
            return Response({"job_id": job_id}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            log_backend_error(f"PredictView: Prediction failed for space '{space_id}': {str(e)}", exc_info=True)
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ResultView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _process_result(self, result, request):
        log_backend_message(f"ResultView._process_result: Processing item. Type: {type(result)}. Value: {result}")
        
        # Recursively process lists and tuples
        if isinstance(result, list) or isinstance(result, tuple):
            log_backend_message(f"ResultView._process_result: Item is a {type(result).__name__}, processing each element recursively.")
            return [self._process_result(item, request) for item in result]

        if isinstance(result, str):
            # EAFP (Easier to Ask for Forgiveness than Permission) approach
            try:
                # Attempt to treat the string as a file path
                log_backend_message(f"ResultView._process_result: Item is a string. Attempting to copy '{result}' as a file.")
                
                # An extra check to avoid trying to copy things that are clearly not paths
                if not os.path.sep in result:
                    log_backend_message(f"ResultView._process_result: '{result}' does not contain a path separator. Assuming it's a regular string.")
                    return result

                user_id = str(request.user.id)
                user_media_dir = os.path.join(settings.MEDIA_ROOT, user_id)
                
                if not os.path.exists(user_media_dir):
                    os.makedirs(user_media_dir)
                    log_backend_message(f"ResultView._process_result: Created user media directory: {user_media_dir}")

                # Create a unique filename to avoid conflicts
                original_filename = os.path.basename(result)
                unique_filename = str(uuid.uuid4()) + os.path.splitext(original_filename)[1]
                destination_path = os.path.join(user_media_dir, unique_filename)
                
                log_backend_message(f"ResultView._process_result: Destination path for copy: {destination_path}")
                
                shutil.copy(result, destination_path)
                log_backend_message("ResultView._process_result: File copied successfully.")
                
                # Construct the public URL
                file_url_path = f"{settings.MEDIA_URL}{user_id}/{unique_filename}"
                url = request.build_absolute_uri(file_url_path)
                
                log_backend_message(f"ResultView._process_result: Successfully converted file path to public URL: '{url}'")
                return url
            except (FileNotFoundError, IsADirectoryError, OSError) as e:
                # This will trigger if `result` is not a valid file path
                log_backend_message(f"ResultView._process_result: Could not treat '{result}' as a file. It's likely a regular string. Error: {e}")
                return result
            except Exception as e:
                # Catch any other unexpected errors during the copy
                log_backend_error(f"ResultView._process_result: An unexpected error occurred while processing '{result}'. Error: {e}", exc_info=True)
                return result
        
        log_backend_message(f"ResultView._process_result: Item is not a string, list, or tuple ({type(result).__name__}), returning as is.")
        return result

    def get(self, request, job_id, *args, **kwargs):
        log_backend_message(f"ResultView: Received result request for job_id: {job_id}")
        job_info = JOBS.get(job_id)
        if job_info is None:
            log_backend_error(f"ResultView: Job with ID {job_id} not found.")
            return Response({"error": "Job not found"}, status=status.HTTP_404_NOT_FOUND)
        
        if job_info['user'] != request.user:
            log_backend_error(f"ResultView: User {request.user} attempted to access job {job_id} owned by {job_info['user']}")
            return Response({"error": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        job = job_info['job']
        try:
            status_name = job.status().code.name.lower()
            log_backend_message(f"ResultView: Job {job_id} status is '{status_name}'.")
            
            if status_name == "finished":
                log_backend_message(f"ResultView: Job {job_id} is finished. Processing final result.")
                raw_results = job.result()
                log_backend_message(f"ResultView: Job {job_id} completed with raw result: {raw_results}")

                if not isinstance(raw_results, list):
                    raw_results = [raw_results]

                final_result = self._process_result(raw_results, request)
                
                JOBS.pop(job_id, None)
                
                # Capture the logs from this final processing step
                final_logs = BACKEND_LOGS.copy()
                BACKEND_LOGS.clear()

                log_backend_message(f"ResultView: Final processed result for job {job_id}: {final_result}")
                return Response({
                    "status": "completed", 
                    "result": final_result,
                    "logs": final_logs  # Include final logs in the response
                }, status=status.HTTP_200_OK)

            elif status_name in ["cancelled", "failed"]:
                log_backend_message(f"ResultView: Job {job_id} ended with terminal status: {status_name}")
                JOBS.pop(job_id, None)
                return Response({"status": status_name, "error": f"Job ended with status: {status_name}"}, status=status.HTTP_200_OK)

            else: # The job is still running
                log_backend_message(f"ResultView: Job {job_id} still processing.")
                # For polling requests, return the current logs
                logs = BACKEND_LOGS.copy()
                BACKEND_LOGS.clear()
                return Response({"status": "processing", "detail": status_name, "logs": logs}, status=status.HTTP_200_OK)

        except Exception as e:
            log_backend_error(f"ResultView: Error processing job {job_id}: {e}", exc_info=True)
            JOBS.pop(job_id, None)
            return Response({"status": "error", "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
