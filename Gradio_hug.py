import os
from gradio_client import Client, file
import webbrowser

def dynamic_gradio_caller(space_id: str):
    """
    Dynamically inspects a Gradio Space API, prioritizes common endpoints,
    and prompts the user for inputs before calling the selected API.
    Handles pre-set examples from config and dedicated example-loading endpoints.

    Args:
        space_id: The ID of the Hugging Face Space to interact with.
    """
    print("-" * 50)
    print(f"Connecting to Space: {space_id}")
    print("-" * 50)

    try:
        # For gated spaces, ensure HF_TOKEN is set as an environment variable
        hf_token = os.getenv("HF_TOKEN")
        client = Client(space_id, hf_token=hf_token,httpx_kwargs={"timeout": 1000},verbose=True)
        print(f"Loaded as API: {client.api_url} ✔")

        if not hasattr(client, 'config') or not client.config:
            print("Error: Could not retrieve client configuration.")
            print("If this is a private or gated Space, please set your HF_TOKEN environment variable.")
            return

        api_config = client.config
        dependencies = api_config.get('dependencies', [])
        components = api_config.get('components', [])

        component_map = {comp['id']: comp for comp in components}
        named_endpoints = [dep for dep in dependencies if dep.get('api_name')]

        if not named_endpoints:
            print("Could not find any named API endpoints for this Space.")
            return

        # --- Endpoint Categorization (Priority, Example Loaders, Others) ---
        priority_names = {"infer", "predict", "run", "generate"}
        example_loader_names = {"example", "sample"}
        
        priority_endpoints = []
        example_loader_endpoints = []
        other_endpoints = []

        for endpoint in named_endpoints:
            api_name = endpoint.get('api_name', '').strip('/').lower()
            if any(p_name in api_name for p_name in priority_names):
                priority_endpoints.append(endpoint)
            elif any(e_name in api_name for e_name in example_loader_names):
                example_loader_endpoints.append(endpoint)
            else:
                other_endpoints.append(endpoint)
        
        # --- MODIFICATION: Pre-load all available examples ---
        print("\nPre-loading examples...")
        all_samples = []
        # 1. Get built-in examples from config
        built_in_examples = api_config.get('examples', [])
        if built_in_examples:
            print(f"Found {len(built_in_examples)} built-in examples.")
            all_samples.extend(built_in_examples)
        
        # 2. Call example-loading endpoints
        for endpoint in example_loader_endpoints:
            endpoint_name = endpoint.get('api_name')
            try:
                print(f"Fetching data from example endpoint: {endpoint_name}...")
                # Assume example endpoints take no args and return a list/tuple of sample values
                sample_data = client.predict(api_name=endpoint_name)
                # Ensure result is a list/tuple for consistency
                if isinstance(sample_data, (list, tuple)):
                    all_samples.append(sample_data)
                else:
                    print(f"Warning: Example endpoint {endpoint_name} returned unexpected format. Skipping.")
            except Exception as e:
                print(f"Warning: Could not load data from {endpoint_name}. Error: {e}")


        # --- Endpoint Selection Menu ---
        menu_options = priority_endpoints if priority_endpoints else named_endpoints
        selected_endpoint = None
        while not selected_endpoint:
            print("\nPlease select a primary endpoint to call:")
            for i, endpoint in enumerate(menu_options):
                api_name = endpoint.get('api_name', f"unnamed_endpoint_{i}")
                print(f"  [{i}] /{api_name.strip('/')}")

            others_choice_index = -1
            # Show "Others" only if there are non-priority endpoints
            if menu_options == priority_endpoints and (other_endpoints or example_loader_endpoints):
                others_choice_index = len(menu_options)
                print(f"  [{others_choice_index}] Others (includes UI helpers and example loaders)")

            try:
                choice_str = input("\nYour choice (Enter number): ")
                if not choice_str: continue
                choice = int(choice_str)

                if menu_options == priority_endpoints and choice == others_choice_index:
                    menu_options = example_loader_endpoints + other_endpoints
                    print("\n--- Other Available Endpoints ---")
                    continue

                if 0 <= choice < len(menu_options):
                    selected_endpoint = menu_options[choice]
                else:
                    print("Invalid choice. Please try again.")
            except (ValueError, IndexError):
                print("Invalid input. Please enter a valid number from the list.")

        selected_api_name = selected_endpoint.get('api_name')
        if not selected_api_name.startswith('/'):
            selected_api_name = f"/{selected_api_name}"
        print(f"\nYou selected primary endpoint: {selected_api_name}")


        # --- MODIFICATION: Integrated Manual Input Loop with Example Options ---
        args_to_pass = []
        input_component_ids = selected_endpoint.get('inputs', [])

        if not input_component_ids:
            print("This endpoint requires no inputs.")
        else:
            print("\nPlease provide the following inputs.")
            print("Tip: For any prompt, press Enter to use the default, or type 'S1', 'S2', etc., to use a sample value.")

            for i, comp_id in enumerate(input_component_ids):
                param_details = component_map.get(comp_id)
                if not param_details:
                    print(f"Warning: Could not find details for component ID {comp_id}. Skipping.")
                    continue

                user_input = None
                props = param_details.get('props', {})
                label = props.get('label', f'Parameter (ID: {comp_id})')
                component = param_details.get('type', 'unknown')
                
                default_value = props.get('value')
                
                # Build the dynamic prompt with default and sample options
                prompt_text = f"\n- {label} ({component})"
                prompt_options = []
                sample_map = {}

                if default_value is not None:
                    default_display = default_value[0] if isinstance(default_value, list) else default_value
                    prompt_options.append(f"default: {default_display}")

                for j, sample_set in enumerate(all_samples):
                    if i < len(sample_set):
                        sample_key = f"s{j+1}"
                        sample_value = sample_set[i]
                        sample_map[sample_key] = sample_value
                        
                        # Display file paths cleanly
                        if isinstance(sample_value, str) and ('/' in sample_value or '\\' in sample_value):
                             prompt_options.append(f"{sample_key.upper()}: [Sample File]")
                        else:
                             prompt_options.append(f"{sample_key.upper()}: {sample_value}")

                if prompt_options:
                    prompt_text += f" [{', '.join(prompt_options)}]"
                prompt_text += ": "

                while True:
                    try:
                        raw_input = input(prompt_text)

                        # Logic to select input based on user response
                        if raw_input.lower() in sample_map:
                            user_input = sample_map[raw_input.lower()]
                            print(f"  > Using Sample '{raw_input.upper()}': {user_input}")
                        elif raw_input == "" and default_value is not None:
                            user_input = default_value
                            print(f"  > Using Default: {user_input}")
                        else:
                            user_input = raw_input # Use the literal input

                        # Process the final user_input based on component type
                        if component in ["number", "slider"] and isinstance(user_input, str):
                            user_input = float(user_input) if '.' in user_input else int(user_input)
                        elif component == "checkbox" and isinstance(user_input, str):
                            user_input = user_input.lower() in ['yes', 'y', 'true', '1']
                        elif component in ["image", "file", "audio", "video"] and isinstance(user_input, str):
                            user_input = file(user_input) if user_input else None
                        elif component == "dropdown":
                            # For dropdowns, we need to find the full choice object
                            choices = props.get('choices', [])
                            matched_choice = None
                            for choice in choices:
                                if isinstance(choice, (list, tuple)) and choice and (str(choice[0]) == str(user_input) or choice == user_input):
                                    matched_choice = choice
                                    break
                                elif str(choice) == str(user_input):
                                    matched_choice = choice
                                    break
                            if matched_choice:
                                user_input = matched_choice
                            else:
                                print("Invalid dropdown choice. Please try again.")
                                continue
                        
                        args_to_pass.append(user_input)
                        break # Exit the while loop for this parameter
                    except (ValueError, TypeError) as e:
                        print(f"Invalid input for this component type. Please try again. Error: {e}")

        # --- API Call and Output Handling ---
        print("\n...Sending request to the API...")
        result = client.predict(*args_to_pass, api_name=selected_api_name)
        print("\n✅ Success! API returned:")
        print(result)

        def handle_output(output_item):
            if isinstance(output_item, str):
                if output_item.startswith(('http://', 'https://')):
                    print(f"Opening URL in browser: {output_item}")
                    webbrowser.open(output_item)
                elif os.path.exists(output_item):
                    print(f"Output file generated at: {os.path.abspath(output_item)}")
            elif isinstance(output_item, dict) and 'path' in output_item and os.path.exists(output_item['path']):
                 print(f"Output file generated at: {os.path.abspath(output_item['path'])}")

        if isinstance(result, (tuple, list)):
            for item in result: handle_output(item)
        else: handle_output(result)

    except Exception as e:
        print(f"\n❌ An error occurred: {e}")

if __name__ == "__main__":
    default_space = "huggingface-projects/gradio-pyi-builder"
    space_id_input = input(f"Enter the Hugging Face Space ID (e.g., '{default_space}'): ")

    if not space_id_input:
        print(f"No Space ID entered. Using default: '{default_space}'")
        space_id_input = default_space

    if space_id_input:
        dynamic_gradio_caller(space_id_input)
    else:
        print("No Space ID. Exiting.")
