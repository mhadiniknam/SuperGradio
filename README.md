---
title: SuperGradio
emoji: 🧩
colorFrom: purple
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
license: mit
---

<div align="center">
  <img src="logo.jpeg" alt="SuperGradio Logo" width="200"/>
  <h1>SuperGradio</h1>
  <p>
    <strong>Visually chain Hugging Face Gradio Spaces to create powerful, multi-model AI workflows.</strong>
  </p>
  <p>
    <a href="#key-features">Key Features</a> •
    <a href="#how-it-works">How It Works</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#usage">Usage</a>
  </p>
</div>

---

SuperGradio transforms the way you interact with AI models on Hugging Face. It provides a dynamic, node-based interface where you can connect multiple Gradio Spaces together, chaining their inputs and outputs to build complex and customized data processing pipelines. No more juggling scripts or APIs—just drag, drop, and connect.

## Key Features

- **Visual Workflow Builder**: Use an intuitive drag-and-drop interface powered by React Flow to design your AI workflows.
- **Connect Any Gradio Space**: Load any public Hugging Face Gradio Space by its ID and SuperGradio will automatically fetch its API, creating a functional node for it.
- **Multi-Model Chaining**: Pipe the output of one model directly into the input of another. SuperGradio handles the data transfer, including files, images, and text.
- **Rich Component Support**: Works with a wide range of Gradio components, including textboxes, numbers, sliders, checkboxes, images, audio, and file uploads.
- **Asynchronous Job Handling**: Long-running models won't block your workflow. SuperGradio runs them in the background and polls for results, keeping the UI responsive.
- **Real-time Logging**: A built-in log panel gives you a transparent view of the entire workflow, from API calls to job statuses, making debugging easy.
- **Smart Endpoint Detection**: Automatically detects the most likely "predict" or "run" endpoint in a Gradio Space but allows you to switch if needed.

## How It Works

SuperGradio consists of a React frontend that communicates with a Django backend.

1.  **Load a Space**: You provide a Hugging Face Space ID (e.g., `gradio/hello-world`).
2.  **Fetch API**: The Django backend, using `gradio_client`, connects to the Space, inspects its API, and sends the structured details (inputs, outputs, component types) back to the frontend.
3.  **Create Node**: The frontend dynamically renders a "Custom Node" for that Space, with handles for each input and output.
4.  **Build Workflow**: You connect nodes by dragging edges between output and input handles. The UI validates that the component types are compatible.
5.  **Run Workflow**: You trigger the workflow with a "Run Node". The frontend traverses the graph you've built.
6.  **Execute & Poll**: For each node, the frontend sends the input data to the backend's `/api/predict/` endpoint. The backend submits a job to the actual Gradio Space and returns a `job_id`. The frontend then polls the `/api/result/{job_id}/` endpoint until the job is complete.
7.  **Handle Results**: If a model outputs a file (like an image or audio), the backend automatically copies it to a public media directory and returns a URL. This URL is then used as the input for the next node in the chain.

<div align="center">
  <img src="https://user-images.githubusercontent.com/10676933/183912321-1c2f1d4a-2e0a-4b3e-a516-1138c8c35e69.gif" alt="SuperGradio Workflow Demo"/>
  <br/>
  <em>A placeholder for a GIF demonstrating building a simple workflow.</em>
</div>

## Tech Stack

-   **Frontend**:
    -   React
    -   React Flow
    -   Axios
-   **Backend**:
    -   Django & Django REST Framework
    -   Gradio Client

## Getting Started

Follow these instructions to set up and run the project locally.

### Prerequisites

-   [Node.js](https://nodejs.org/) (v18 or later)
-   [Python](https://www.python.org/) (v3.10 or later)
-   [Git](https://git-scm.com/)
-   A Hugging Face account and an [Access Token](https://huggingface.co/settings/tokens) (for private/gated Spaces).

### Backend Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/SuperGradio.git
    cd SuperGradio/backend
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv venv
    source venv/bin/activate
    # On Windows, use: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up environment variables:**
    If you plan to use private or gated Hugging Face Spaces, create a `.env` file in the `backend` directory and add your token:
    ```
    HF_TOKEN=hf_your_token_here
    ```

5.  **Run database migrations:**
    ```bash
    python manage.py migrate
    ```

6.  **Start the Django server:**
    ```bash
    python manage.py runserver
    ```
    The backend API will be available at `http://localhost:8000`.

### Frontend Setup

1.  **Navigate to the frontend directory:**
    (In a new terminal)
    ```bash
    cd SuperGradio/frontend
    ```

2.  **Install dependencies:**
    ```bash
    npm install
    ```

3.  **Start the React development server:**
    ```bash
    npm start
    ```
    The application will open automatically in your browser at `http://localhost:3000`.

## Usage

1.  **Add a Space Node**: Click the `+ Add Space Node` button.
2.  **Load a Model**: In the new node, enter a Hugging Face Space ID (e.g., `gradio/image-classifer` or `espnet/kan-bayashi_csmsc_tts_train_tacotron2_raw_phn_pypinyin_g2p_phone_train.loss.best`) and click `Load`. The node will transform to show the model's inputs and outputs.
3.  **Add an Output Node**: Click `+ Add Output Node`. This node will display the final result of a chain.
4.  **Connect the Nodes**: Drag a line from the output handle of your Space Node to the input handle of the Output Node.
5.  **Provide Input**: Fill in any required inputs on the Space Node (e.g., type text, upload an image).
6.  **Run the Workflow**: Add a `Run Node`, connect its output to the input of your Space Node, and click the `Run Flow` button.
7.  **View Results**: Watch the logs in the bottom panel and see the final result appear in the Output Node.

---

<p align="center">
  Licensed under the MIT License.
</p>

