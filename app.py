import streamlit as st
from PIL import Image

st.title("Yu-Gi-Oh Deck Trainer")

st.write("Hello Duelists! Welcome to the Yu-Gi-Oh Deck Trainer app.")

st.write("This app will help you practice and improve your skills with your Yu-Gi-Oh deck.")

st.header("Upload Your Deck Images")

uploaded_files = st.file_uploader ("Upload images of your Yu-Gi-Oh cards", accept_multiple_files=True, type=["jpg", "png", "jpeg"])

if uploaded_files:
    st.write(f"{len(uploaded_files)} card(s) uploaded successfully!")

    st.subheader("Preview of Uploaded Cards")
    for file in uploaded_files:
        img = Image.open(file)
        st.image(img, caption=file.name, use_column_width=True)
            