import io

import pandas as pd
import streamlit as st

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None


def read_uploaded_text(file) -> str:
    suffix = file.name.lower().rsplit(".", 1)[-1] if "." in file.name else ""
    data = file.read()

    if suffix == "pdf":
        if PdfReader is None:
            st.warning("PDF support requires pypdf. Install requirements.txt, then restart the app.")
            return ""

        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    return data.decode("utf-8", errors="ignore")


def read_ratio_file(file) -> pd.DataFrame:
    suffix = file.name.lower().rsplit(".", 1)[-1] if "." in file.name else ""

    if suffix in {"xlsx", "xls"}:
        return pd.read_excel(file)

    if suffix == "csv":
        return pd.read_csv(file)

    raise ValueError("Upload an Excel or CSV ratio file.")
