import streamlit as st
import pandas as pd
import vertexai
from vertexai.generative_models import GenerativeModel as genai
from google.auth import default
import os

st.set_page_config(page_title="GCP Architecture Diagram Generator", layout="wide")

st.title("GCP Bill of Material to Architecture Diagram")


# --- REFACTORED CODE STARTS HERE ---

@st.cache_resource
def get_model():
    """Caches and returns a generative model instance."""
    # Model names on Vertex AI can differ. 'gemini-1.5-flash-001' is a good, recent choice.
    return genai("gemini-2.5-flash")

def initialize_vertex_ai():
    """
    Initializes the Vertex AI SDK and session state.
    Returns True on success, False on failure.
    """
    # If already initialized, no need to do it again.
    if "vertex_ai_initialized" in st.session_state:
        return True

    try:
        # Get credentials from the environment (e.g., Cloud Run service account)
        credentials, project_id = default()
        location = os.getenv('GCP_REGION', 'asia-south1')

        # Initialize the Vertex AI SDK
        vertexai.init(project=project_id, location=location, credentials=credentials)

        # Set session state variables upon successful initialization
        st.session_state.vertex_ai_initialized = True
        st.session_state.project_id = project_id
        return True

    except Exception as e:
        st.error(
            f"❌ Authentication Error: Could not initialize Vertex AI. Please ensure the service account has the 'Vertex AI User' role. Details: {e}")
        # Clean up potentially partially set state on failure
        if "vertex_ai_initialized" in st.session_state:
            del st.session_state.vertex_ai_initialized
        if "project_id" in st.session_state:
            del st.session_state.project_id
        return False


def main():
    # First, try to initialize Vertex AI. If it fails, stop the app.
    if not initialize_vertex_ai():
        st.stop()

    # If initialization is successful, we can safely get the model and project_id.
    project_id = st.session_state.get('project_id', 'N/A')  # Use .get() for safe access
    st.sidebar.success(f"✅ Authenticated with project: **{project_id}**")

    # --- The rest of your application logic remains the same ---
    uploaded_file = st.file_uploader("Upload your GCP BoQ CSV file", type=["csv"])
    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
            st.subheader("Uploaded BoQ Data")
            st.write(df)

            column_to_use = None
            if "service_display_name" in df.columns:
                column_to_use = "service_display_name"
            elif "Service Description" in df.columns:
                column_to_use = "Service Description"
            elif "SKU Description" in df.columns:
                column_to_use = "SKU Description"

            if column_to_use:
                services = df.dropna(subset=[column_to_use])[column_to_use].astype(str).tolist()
            else:
                st.error(
                    "Could not find a column with service descriptions (e.g., 'service_display_name', 'Service Description', or 'SKU Description').")
                st.stop()

            # ... (your existing code for processing and generation) ...
            # (No changes needed in the Gemini calls or diagram generation logic)
            model = get_model()

            # Use Gemini to extract a clean list of services
            with st.spinner("Extracting GCP services using Gemini..."):
                prompt = f"""
                                From the following list of service descriptions, extract the unique GCP service names.
                                For example, if the description is 'Cloud Storage Standard Class A Operations', the service is 'Google Cloud Storage'.
                                Provide the output as a comma-separated list.

                                Service Descriptions:
                                {', '.join(services)}
                                """
                response = model.generate_content(prompt)
                cleaned_services = response.text.strip()

            st.subheader("Extracted GCP Services")
            st.write(cleaned_services)

            st.subheader("Choose Diagram Format")
            diagram_format = "Mermaid"

            if diagram_format == "Mermaid":
                # Use Gemini to generate the architecture diagram in MermaidJS format
                with st.spinner("Generating Mermaid diagram using Gemini..."):
                    prompt = f"""
                                    Based on the following list of GCP services, generate a complete GCP architecture diagram in MermaidJS format.
                                    The diagram should show how these services typically interact with each other.
                                    Use standard GCP icons where possible.
                                    Do not include any comments in the MermaidJS code.

                                    Services:
                                    {cleaned_services}

                                    Example of a MermaidJS diagram with GCP Components:
                                    graph TD
                                        A["<br>Compute Engine"]
                                        B["<br>Cloud Storage"]
                                        A --> B

                                    Provide only the MermaidJS code.
                                    """
                    response = model.generate_content(prompt)
                    mermaid_code = response.text.strip().replace("`mermaid", "").replace("`", "")

                st.subheader("Generated Mermaid Diagram")
                st.code(mermaid_code, language="mermaid")

        except Exception as e:
            st.error(f"An error occurred during processing: {e}")
    else:
        st.info("Please upload a CSV file to begin.")


if __name__ == "__main__":
    main()