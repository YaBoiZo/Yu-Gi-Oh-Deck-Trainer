import streamlit as st
from PIL import Image
import pytesseract


st.title("Yu-Gi-Oh Deck Trainer")

st.write("Hello Duelists! Welcome to the Yu-Gi-Oh Deck Trainer app.")

st.write("This app will help you practice and improve your skills with your Yu-Gi-Oh deck.")

st.header("Upload Your Deck Images")

uploaded_files = st.file_uploader ("Upload images of your Yu-Gi-Oh cards", accept_multiple_files=True, type=["jpg", "png", "jpeg"])

def extract_card_name(image):
    width, height = image.size
    name_area = image.crop((0, 0, width, int(height * 0.20)))
    gray = name_area.convert('L')
    bw = gray.point(lambda x: 0 if x < 140 else 255)
    text = pytesseract.image_to_string(bw, config='--psm 7')
    return text.strip()


if uploaded_files:
    st.write(f"{len(uploaded_files)} card(s) uploaded successfully!")

    st.subheader("Preview of Uploaded Cards")
    for file in uploaded_files:
        img = Image.open(file)
        st.image(img, caption=file.name, use_column_width=True)

        card_name = extract_card_name(img)
        st.write(f"Extracted Card Name: **{card_name}**")
            