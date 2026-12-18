"""CampusSync entry point. Starter scaffold; feature modules are team deliverables."""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="CampusSync", page_icon="🍊", layout="wide")
st.sidebar.title("CampusSync")
role = st.sidebar.radio("Demo workspace", ["Student", "Restaurant"])
st.sidebar.caption("Prototype only • simulated orders and estimates")

root = Path(__file__).resolve().parent
required = [root / "campussync/core/service.py"]
required.append(root / ("campussync/student/ui.py" if role == "Student"
                        else "campussync/operations/ui.py"))
if not all(path.is_file() for path in required):
    st.info("Starter scaffold: implement the assigned modules using docs/TECHNICAL_CONTRACT.md.")
    st.stop()

from campussync.core.service import CampusSyncService

service = CampusSyncService(db_path=root / "data/campussync.db")
service.initialize()
if role == "Student":
    from campussync.student.ui import show_student
    show_student(service)
else:
    from campussync.operations.ui import show_restaurant
    show_restaurant(service)
