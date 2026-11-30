import requests
import streamlit as st

st.set_page_config(
    page_title="Personal AI Knowledge Hub", page_icon="🧠", layout="wide"
)
api = st.sidebar.text_input("API URL", "http://localhost:8000").rstrip("/")
st.title("🧠 Personal AI Knowledge Hub")
st.caption("Ask questions across your documents and indexed websites.")

chat_tab, add_tab, library_tab = st.tabs(
    ["💬 Chat", "📥 Add knowledge", "📚 Library"]
)

with chat_tab:
    if "history" not in st.session_state:
        st.session_state.history = []

    for message in st.session_state.history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask about your knowledge base...")
    if question:
        st.session_state.history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Retrieving relevant knowledge..."):
                try:
                    response = requests.post(
                        f"{api}/chat", json={"question": question}, timeout=240
                    )
                    response.raise_for_status()
                    data = response.json()
                    st.markdown(data["answer"])
                    if data.get("sources"):
                        with st.expander("Retrieved sources"):
                            for source in data["sources"]:
                                st.write(
                                    f"{source['source']} · {source['type']} · "
                                    f"distance {source['distance']}"
                                )
                    st.session_state.history.append(
                        {"role": "assistant", "content": data["answer"]}
                    )
                except requests.RequestException as error:
                    st.error(f"Could not reach the API: {error}")

with add_tab:
    st.subheader("Upload files")
    uploads = st.file_uploader(
        "Choose files",
        type=[
            "pdf", "docx", "txt", "md", "csv", "xlsx", "xls", "pptx",
            "png", "jpg", "jpeg", "tif", "tiff", "bmp", "eml",
        ],
        accept_multiple_files=True,
    )
    if st.button("Index files", disabled=not uploads):
        for uploaded_file in uploads:
            try:
                response = requests.post(
                    f"{api}/ingest/file",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type or "application/octet-stream",
                        )
                    },
                    timeout=300,
                )
                response.raise_for_status()
                st.success(
                    f"{uploaded_file.name}: {response.json()['chunks']} chunks indexed"
                )
            except requests.RequestException as error:
                st.error(f"{uploaded_file.name}: {error}")

    st.divider()
    st.subheader("Add a website")
    url = st.text_input("Public webpage URL", placeholder="https://example.com")
    if st.button("Index website", disabled=not url):
        try:
            response = requests.post(
                f"{api}/ingest/website", json={"url": url}, timeout=60
            )
            response.raise_for_status()
            st.success(response.json())
        except requests.RequestException as error:
            st.error(str(error))

    st.info(
        "Email support: upload exported .eml files. Live Gmail/Outlook OAuth "
        "synchronization is not included in this starter."
    )

with library_tab:
    if st.button("Refresh"):
        st.rerun()
    try:
        response = requests.get(f"{api}/documents", timeout=20)
        response.raise_for_status()
        documents = response.json()
        if not documents:
            st.info("No indexed sources yet.")
        for document in documents:
            st.write(
                f"**{document['name']}** · {document['type']} · "
                f"{document['chunks']} chunks · {document['created_at']}"
            )
    except requests.RequestException as error:
        st.error(f"Cannot connect to backend: {error}")
