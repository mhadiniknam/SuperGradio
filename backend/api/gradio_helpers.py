import os
from gradio_client import Client

def get_space_details(space_id: str):
    """
    Connects to a Gradio Space and returns its structured API details.
    This is a non-interactive function designed for backend use.
    """
    try:
        hf_token = os.getenv("HF_TOKEN")
        client = Client(space_id, hf_token=hf_token,httpx_kwargs={"timeout": 1000},verbose=True)

        if not hasattr(client, 'config') or not client.config:
            raise Exception("Could not retrieve client configuration. If this is a private or gated Space, please set your HF_TOKEN environment variable.")

        api_config = client.config
        dependencies = api_config.get('dependencies', [])
        components = api_config.get('components', [])
        
        component_map = {comp['id']: comp for comp in components}
        named_endpoints = [dep for dep in dependencies if dep.get('api_name')]

        if not named_endpoints:
            raise Exception("Could not find any named API endpoints for this Space.")

        # Endpoint Categorization and Selection
        priority_names = {"infer", "predict", "run", "generate"}
        
        # Find the first priority endpoint if it exists
        preferred_endpoint_api_name = None
        for endpoint in named_endpoints:
            api_name = endpoint.get('api_name', '')
            if not api_name.startswith('/'):
                api_name = '/' + api_name
            if any(p_name in api_name.lower() for p_name in priority_names):
                preferred_endpoint_api_name = api_name
                break
        
        # If no priority endpoint, pick the first one from all named endpoints
        if not preferred_endpoint_api_name and named_endpoints:
            first_endpoint_api_name = named_endpoints[0].get('api_name', '')
            if not first_endpoint_api_name.startswith('/'):
                first_endpoint_api_name = '/' + first_endpoint_api_name
            preferred_endpoint_api_name = first_endpoint_api_name

        endpoints_data = []
        for endpoint in named_endpoints:
            api_name = endpoint.get('api_name', '')
            if not api_name.startswith('/'):
                api_name = '/' + api_name
            
            is_preferred = (api_name == preferred_endpoint_api_name)

            input_components = []
            for comp_id in endpoint.get('inputs', []):
                param_details = component_map.get(comp_id)
                if param_details:
                    input_components.append({
                        "id": comp_id,
                        "label": param_details.get('props', {}).get('label', f'param_{comp_id}'),
                        "type": param_details.get('type', 'unknown'),
                        "props": param_details.get('props', {})
                    })
            
            output_components = []
            for comp_id in endpoint.get('outputs', []):
                 param_details = component_map.get(comp_id)
                 if param_details:
                    output_components.append({
                        "id": comp_id,
                        "label": param_details.get('props', {}).get('label', f'param_{comp_id}'),
                        "type": param_details.get('type', 'unknown'),
                        "props": param_details.get('props', {})
                    })

            endpoints_data.append({
                "api_name": api_name,
                "is_preferred": is_preferred,
                "inputs": input_components,
                "outputs": output_components
            })

        return {
            "space_id": space_id,
            "api_url": client.api_url,
            "endpoints": endpoints_data
        }

    except Exception as e:
        # Re-raise the exception to be handled by the caller
        raise e