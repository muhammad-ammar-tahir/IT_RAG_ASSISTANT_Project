"""Streamlit frontend for the Harborline Enterprise IT RAG Assistant."""

from __future__ import annotations

import os

import httpx
import streamlit as st

API_BASE_URL = os.getenv("RAG_API_URL", "http://127.0.0.1:8000")
CATEGORIES = ["network", "security", "hardware", "software", "cloud_devops"]

st.set_page_config(
    page_title="Harborline IT Knowledge Assistant",
    page_icon="🛡️",
    layout="wide",
)

st.title("Harborline IT Knowledge Assistant")
st.caption("Grounded Enterprise IT Helpdesk & Infrastructure RAG")

with st.sidebar:
    st.header("Query & Access Controls")
    role = st.selectbox("Active Role (RBAC)", ["employee", "it_support", "admin"], index=0)
    mode = st.selectbox("Retrieval Mode", ["hybrid", "dense", "bm25"], index=0)
    top_k = st.slider("Top-K Chunks", min_value=1, max_value=10, value=5)
    selected_categories = st.multiselect(
        "Category Filter (optional)",
        options=CATEGORIES,
        default=[],
    )
    st.divider()
    try:
        health_resp = httpx.get(f"{API_BASE_URL}/health", timeout=5.0)
        if health_resp.status_code == 200:
            h = health_resp.json()
            st.success(f"API Online | Chunks: {h['indexed_chunks']} | Config: {h['chunk_config']}")
        else:
            st.warning(f"API returned HTTP {health_resp.status_code}")
    except httpx.RequestError:
        st.error("API Offline — start FastAPI with `uvicorn api.main:app --reload`")

tab_names = ["Ask", "Sources"]
if role == "admin":
    tab_names.append("Upload")
tabs = st.tabs(tab_names)


def _handle_api_error(resp: httpx.Response) -> None:
    try:
        detail = resp.json().get("detail", resp.text)
    except Exception:
        detail = resp.text
    if resp.status_code == 401:
        st.error(f"Authentication error (401): {detail}")
    elif resp.status_code == 403:
        st.error(f"Access denied (403): {detail}")
    elif resp.status_code == 422:
        st.warning(f"Validation error (422): {detail}")
    else:
        st.error(f"API error ({resp.status_code}): {detail}")


with tabs[0]:
    st.subheader("Ask an IT Policy or Runbook Question")
    question = st.text_area(
        "Enter your question",
        placeholder="e.g., What is the absolute session lifetime for Cisco Secure Client VPN?",
        height=100,
    )
    if st.button("Submit", type="primary"):
        category_arg = selected_categories[0] if len(selected_categories) == 1 else None
        payload = {
            "question": question,
            "role": role,
            "mode": mode,
            "top_k": top_k,
            "category": category_arg,
        }
        headers = {"X-User-Role": role}
        try:
            with st.spinner("Retrieving authorized evidence and generating answer..."):
                resp = httpx.post(
                    f"{API_BASE_URL}/ask",
                    json=payload,
                    headers=headers,
                    timeout=60.0,
                )
            if resp.status_code != 200:
                _handle_api_error(resp)
            else:
                data = resp.json()
                col1, col2, col3 = st.columns(3)
                col1.metric("Latency", f"{data['latency_ms']:.1f} ms")
                col2.metric("Method", data["method"].upper())
                if data["abstained"]:
                    col3.warning("Status: Abstained")
                    st.warning("Not enough evidence")
                    st.info(data["answer"])
                else:
                    col3.success("Status: Grounded")
                    st.markdown(data["answer"])

                with st.expander(f"Citations ({len(data['citations'])})", expanded=not data["abstained"]):
                    if not data["citations"]:
                        st.caption("No citations available.")
                    for cit in data["citations"]:
                        st.markdown(
                            f"**[{cit['label']}]** `{cit['chunk_id']}` — "
                            f"*{cit['filename']}* (score: `{cit['score']}`)"
                        )
                        st.code(cit["snippet"], language=None)
        except httpx.RequestError:
            st.error("API is unreachable. Confirm FastAPI is running on " + API_BASE_URL)

with tabs[1]:
    st.subheader(f"Authorized Knowledge Sources for `{role}`")
    try:
        resp = httpx.get(
            f"{API_BASE_URL}/sources",
            headers={"X-User-Role": role},
            timeout=15.0,
        )
        if resp.status_code != 200:
            _handle_api_error(resp)
        else:
            src_data = resp.json()
            st.caption(f"Showing {src_data['count']} authorized documents.")
            st.dataframe(src_data["sources"], use_container_width=True)
    except httpx.RequestError:
        st.error("API is unreachable. Confirm FastAPI is running on " + API_BASE_URL)

if role == "admin" and len(tabs) == 3:
    with tabs[2]:
        st.subheader("Upload & Index New Document (Admin Only)")
        uploaded = st.file_uploader(
            "Choose a document",
            type=["md", "txt", "csv", "pdf", "docx"],
        )
        up_category = st.selectbox("Category", CATEGORIES)
        up_title = st.text_input("Document Title", placeholder="e.g., Kubernetes RBAC Standard")
        up_roles = st.multiselect(
            "Allowed Roles",
            options=["employee", "it_support", "admin"],
            default=["employee", "it_support", "admin"],
        )
        up_version = st.text_input("Version", value="1.0")
        up_owner = st.text_input("Owner", value="IT Operations")

        if st.button("Upload and Index"):
            if uploaded is None or not up_title.strip() or not up_roles:
                st.warning("Please provide a file, title, and at least one allowed role.")
            else:
                progress = st.progress(20, text="Uploading document to FastAPI...")
                try:
                    files = {"file": (uploaded.name, uploaded.getvalue())}
                    form_data = {
                        "category": up_category,
                        "title": up_title.strip(),
                        "allowed_roles": "|".join(up_roles),
                        "version": up_version.strip(),
                        "owner": up_owner.strip(),
                    }
                    resp = httpx.post(
                        f"{API_BASE_URL}/upload",
                        files=files,
                        data=form_data,
                        headers={"X-User-Role": role},
                        timeout=120.0,
                    )
                    progress.progress(100, text="Complete")
                    if resp.status_code != 200:
                        _handle_api_error(resp)
                    else:
                        res_json = resp.json()
                        st.success(
                            f"Indexed `{res_json['doc_id']}` ({res_json['filename']}): "
                            f"{res_json['chunks_indexed']} new chunks "
                            f"(total in collection: {res_json['total_collection_chunks']})."
                        )
                except httpx.RequestError:
                    st.error("API is unreachable. Confirm FastAPI is running on " + API_BASE_URL)
