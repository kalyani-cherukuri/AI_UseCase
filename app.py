import streamlit as st

import os


import sys

# Fix path for imports
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from models.llm import get_chat_model

from models.embeddings import load_pdfs, create_vector_store, retrieve_docs
from models.database import init_db
from models.booking_model import save_booking, fetch_all_bookings
from utils.email_utils import send_email

# ------------------ APP CONFIG ------------------
st.set_page_config(
    page_title="AI Booking Assistant",
    page_icon="🤖",
    layout="wide"
)

# ------------------ INIT DB ------------------
init_db()

# ------------------ SESSION STATE ------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = None

if "booking" not in st.session_state:
    st.session_state.booking = {
        "name": None,
        "email": None,
        "phone": None,
        "type": None,
        "date": None,
        "time": None
    }

# ------------------ MODEL ------------------

# Initialize chat model (GLOBAL)
chat_model = get_chat_model()


# ------------------ SIDEBAR ------------------
with st.sidebar:
    st.title("Navigation")
    page = st.radio(
        "Go to:",
        ["Chat", "Admin Dashboard", "Instructions"]
    )

    st.divider()
    st.subheader("📄 Upload PDFs (RAG)")
    uploaded_files = st.file_uploader(
        "Upload one or more PDFs",
        type=["pdf"],
        accept_multiple_files=True
    )

    if uploaded_files:
        with st.spinner("Processing PDFs..."):
            text = load_pdfs(uploaded_files)
            st.session_state.vectorstore = create_vector_store(text)
        st.success("PDFs processed successfully")

    if page == "Chat":
        st.divider()
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.session_state.booking = {k: None for k in st.session_state.booking}
            st.rerun()

# ------------------ HELPERS ------------------
def is_booking_intent(text):
    keywords = ["book", "appointment", "schedule", "reserve"]
    return any(k in text.lower() for k in keywords)

def next_missing_field():
    for key, value in st.session_state.booking.items():
        if value is None:
            return key
    return None

def booking_question(field):
    questions = {
        "name": "What is your name?",
        "email": "Please provide your email address.",
        "phone": "Your phone number?",
        "type": "What service do you want to book?",
        "date": "Preferred date (YYYY-MM-DD)?",
        "time": "Preferred time?"
    }
    return questions.get(field)

# ------------------ CHAT PAGE ------------------
if page == "Chat":
    st.title("🤖 AI Booking Assistant")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_input := st.chat_input("Type your message..."):
        st.session_state.messages.append(
            {"role": "user", "content": user_input}
        )

        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            # -------- BOOKING FLOW --------
            if is_booking_intent(user_input) or any(
                v is not None for v in st.session_state.booking.values()
            ):
                field = next_missing_field()

                if field:
                    st.session_state.booking[field] = user_input
                    next_field = next_missing_field()

                    if next_field:
                        response = booking_question(next_field)
                    else:
                        response = f"""
### ✅ Please confirm your booking:

- **Name:** {st.session_state.booking['name']}
- **Email:** {st.session_state.booking['email']}
- **Phone:** {st.session_state.booking['phone']}
- **Service:** {st.session_state.booking['type']}
- **Date:** {st.session_state.booking['date']}
- **Time:** {st.session_state.booking['time']}

Type **Yes** to confirm or **No** to cancel.
"""
                else:
                    if user_input.lower() == "yes":
                        booking_id = save_booking(
                            {
                                "name": st.session_state.booking["name"],
                                "email": st.session_state.booking["email"],
                                "phone": st.session_state.booking["phone"]
                            },
                            {
                                "type": st.session_state.booking["type"],
                                "date": st.session_state.booking["date"],
                                "time": st.session_state.booking["time"]
                            }
                        )

                        send_email(
                            st.session_state.booking["email"],
                            "Booking Confirmation",
                            f"Your booking is confirmed.\nBooking ID: {booking_id}"
                        )

                        response = f"🎉 **Booking confirmed!**\n\nYour Booking ID is **{booking_id}**"
                        st.session_state.booking = {k: None for k in st.session_state.booking}

                    else:
                        response = "❌ Booking cancelled."
                        st.session_state.booking = {k: None for k in st.session_state.booking}

            # -------- RAG / NORMAL CHAT --------
            else:
                if st.session_state.vectorstore:
                    docs = retrieve_docs(st.session_state.vectorstore, user_input)
                    context = "\n".join(d.page_content for d in docs)
                    response = chat_model.invoke(
                        f"Context:\n{context}\n\nQuestion:\n{user_input}"
                    ).content
                else:
                    response = chat_model.invoke(user_input).content

            st.markdown(response)
            st.session_state.messages.append(
                {"role": "assistant", "content": response}
            )

# ------------------ ADMIN DASHBOARD ------------------
elif page == "Admin Dashboard":
    st.title("📊 Admin Dashboard")
    bookings = fetch_all_bookings()
    st.dataframe(bookings, use_container_width=True)

# ------------------ INSTRUCTIONS ------------------
else:
    st.title("📘 Instructions")
    st.markdown("""
### How to Use
1. Upload PDFs to enable RAG-based Q&A
2. Ask questions from documents
3. Say *book appointment* to start booking
4. Confirm details before saving
5. Admin can view bookings in dashboard

### Notes
- SQLite may reset on redeploy (acceptable)
- Email failures are handled gracefully
""")
