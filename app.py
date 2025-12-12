import streamlit as st
from PIL import Image
import numpy as np
import json
import os
import base64
from io import BytesIO
import random


DECKS_FILE = "decks.json"


# ======================================================
#  IMAGE HELPERS
# ======================================================

def crop_artwork_area(full_image: Image.Image) -> Image.Image:
    """
    Crops the artwork area from a full Yu-Gi-Oh card image
    using approximate fixed proportions.
    """
    img_np = np.array(full_image)
    h, w, _ = img_np.shape

    left = int(w * 0.13)
    right = int(w * 0.87)
    top = int(h * 0.19)
    bottom = int(h * 0.60)

    cropped = img_np[top:bottom, left:right]
    return Image.fromarray(cropped)


def pil_to_bytes(img: Image.Image) -> bytes:
    """Convert PIL image to raw PNG bytes."""
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def bytes_to_pil(data: bytes) -> Image.Image:
    """Convert raw PNG bytes back to a PIL Image."""
    return Image.open(BytesIO(data))


# ======================================================
#  STORAGE HELPERS (SAVE/LOAD)
# ======================================================

def encode_image(img_bytes: bytes | None) -> str | None:
    if img_bytes is None:
        return None
    return base64.b64encode(img_bytes).decode()


def decode_image(b64str: str | None) -> bytes | None:
    if b64str is None:
        return None
    return base64.b64decode(b64str)


def save_decks_to_file(decks):
    encoded = []

    for deck in decks:
        deck_copy = {
            "name": deck["name"],
            "cards": []
        }

        for c in deck["cards"]:
            deck_copy["cards"].append({
                "name": c["name"],
                "description": c["description"],
                "image": encode_image(c["image"]),
            })

        encoded.append(deck_copy)

    with open(DECKS_FILE, "w") as f:
        json.dump(encoded, f)


def load_decks_from_file():
    if not os.path.exists(DECKS_FILE):
        return []

    with open(DECKS_FILE, "r") as f:
        data = json.load(f)

    decks = []
    for d in data:
        deck_obj = {"name": d["name"], "cards": []}

        for c in d["cards"]:
            deck_obj["cards"].append({
                "name": c["name"],
                "description": c["description"],
                "image": decode_image(c["image"]),
            })

        decks.append(deck_obj)
    return decks


# ======================================================
#  SESSION INIT
# ======================================================

if "decks" not in st.session_state:
    st.session_state.decks = load_decks_from_file()

if "selected_deck" not in st.session_state:
    st.session_state.selected_deck = None

if "new_deck_mode" not in st.session_state:
    st.session_state.new_deck_mode = False

if "new_card_mode" not in st.session_state:
    st.session_state.new_card_mode = False

if "edit_card_mode" not in st.session_state:
    st.session_state.edit_card_mode = False

if "delete_card_mode" not in st.session_state:
    st.session_state.delete_card_mode = False

if "quiz_mode" not in st.session_state:
    st.session_state.quiz_mode = False

# For editing/deleting cards
if "edit_card_index" not in st.session_state:
    st.session_state.edit_card_index = None

if "delete_card_index" not in st.session_state:
    st.session_state.delete_card_index = None


# ======================================================
#  MAIN UI LAYOUT
# ======================================================

st.title("Yu-Gi-Oh Deck Trainer")


# ======================================================
#  MODE 1 — CREATE NEW DECK
# ======================================================
if st.session_state.new_deck_mode:

    st.subheader("Create New Deck")

    with st.form("new_deck_form", clear_on_submit=True):
        name = st.text_input("Deck Name")

        c, d = st.columns(2)
        create = c.form_submit_button("Create")
        cancel = d.form_submit_button("Cancel")

        if create and name.strip():
            st.session_state.decks.append({"name": name.strip(), "cards": []})
            save_decks_to_file(st.session_state.decks)
            st.session_state.new_deck_mode = False
            st.rerun()

        if cancel:
            st.session_state.new_deck_mode = False
            st.rerun()


# ======================================================
#  MODE 2 — DECK LIST / TILE UI
# ======================================================
elif st.session_state.selected_deck is None:

    st.subheader("Your Decks")

    cols = st.columns(3)

    # Render deck tiles
    for i, deck in enumerate(st.session_state.decks):
        col = cols[i % 3]
        with col:
            if st.button(deck["name"], key=f"deck_{i}", use_container_width=True):
                st.session_state.selected_deck = deck["name"]
                st.rerun()

    st.write("---")

    if st.button("+ Create New Deck"):
        st.session_state.new_deck_mode = True
        st.rerun()


# ======================================================
#  MODE 3 — INSIDE A DECK
# ======================================================
else:

    # Load current deck object
    deck = next(d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck)

    st.header(deck["name"])

    # -------------------------
    # QUIZ MODE
    # -------------------------
    if st.session_state.quiz_mode:

        st.subheader("Quiz: What card is this?")

        # Pick a random card
        if "quiz_card" not in st.session_state:
            st.session_state.quiz_card = random.choice(deck["cards"])

        target = st.session_state.quiz_card

        # Show image
        if target["image"]:
            st.image(target["image"], width=250)

        # Generate choices
        choices = [target["name"]]
        while len(choices) < 4 and len(deck["cards"]) >= 4:
            c = random.choice(deck["cards"])["name"]
            if c not in choices:
                choices.append(c)

        random.shuffle(choices)

        answer = st.radio("Choose the card:", choices)

        if st.button("Submit Answer"):
            if answer == target["name"]:
                st.success("Correct!")
            else:
                st.error(f"Wrong — the correct answer was {target['name']}")

            del st.session_state.quiz_card

        if st.button("Exit Quiz"):
            st.session_state.quiz_mode = False
            st.rerun()

        st.stop()

    # -------------------------
    # EDIT CARD MODE
    # -------------------------
    if st.session_state.edit_card_mode:

        idx = st.session_state.edit_card_index
        card = deck["cards"][idx]

        st.subheader(f"Editing: {card['name']}")

        with st.form("edit_form", clear_on_submit=True):
            newname = st.text_input("Card Name", value=card["name"])
            newdesc = st.text_area("Card Description", value=card["description"])
            newimg = st.file_uploader("Replace Artwork", type=["png", "jpg", "jpeg"])

            save = st.form_submit_button("Save")
            cancel = st.form_submit_button("Cancel")

            if save:
                card["name"] = newname
                card["description"] = newdesc

                if newimg:
                    img = Image.open(newimg)
                    art = crop_artwork_area(img)
                    card["image"] = pil_to_bytes(art)

                save_decks_to_file(st.session_state.decks)
                st.session_state.edit_card_mode = False
                st.rerun()

            if cancel:
                st.session_state.edit_card_mode = False
                st.rerun()

        st.stop()

    # -------------------------
    # DELETE CARD MODE
    # -------------------------
    if st.session_state.delete_card_mode:

        idx = st.session_state.delete_card_index
        card = deck["cards"][idx]

        st.subheader("Delete Card")
        st.warning(f"Are you sure you want to delete **{card['name']}**?")

        c1, c2 = st.columns(2)

        if c1.button("Yes, Delete"):
            deck["cards"].pop(idx)
            save_decks_to_file(st.session_state.decks)
            st.session_state.delete_card_mode = False
            st.rerun()

        if c2.button("Cancel"):
            st.session_state.delete_card_mode = False
            st.rerun()

        st.stop()

    # -------------------------
    # ADD CARD MODE
    # -------------------------
    if st.session_state.new_card_mode:

        st.subheader("Add New Card")

        with st.form("add_form", clear_on_submit=True):
            name = st.text_input("Card Name")
            desc = st.text_area("Card Description")
            img_file = st.file_uploader("Upload Full Card Image", type=["png", "jpg", "jpeg"])

            save = st.form_submit_button("Add Card")
            cancel = st.form_submit_button("Cancel")

            if save:
                art_bytes = None

                if img_file:
                    full = Image.open(img_file)
                    art = crop_artwork_area(full)
                    art_bytes = pil_to_bytes(art)

                deck["cards"].append({
                    "name": name,
                    "description": desc,
                    "image": art_bytes
                })

                save_decks_to_file(st.session_state.decks)

                st.session_state.new_card_mode = False
                st.rerun()

            if cancel:
                st.session_state.new_card_mode = False
                st.rerun()

        st.stop()


    # -------------------------
    # NORMAL DECK VIEW
    # -------------------------
    st.subheader("Cards in this deck:")

    if len(deck["cards"]) == 0:
        st.info("No cards yet. Add one!")
    else:
        for i, card in enumerate(deck["cards"]):
            st.write(f"### {card['name']}")
            st.write(card["description"])

            if card["image"]:
                st.image(card["image"], width=220)

            c1, c2, c3 = st.columns(3)

            if c1.button("Edit", key=f"edit{i}"):
                st.session_state.edit_card_mode = True
                st.session_state.edit_card_index = i
                st.rerun()

            if c2.button("Delete", key=f"delete{i}"):
                st.session_state.delete_card_mode = True
                st.session_state.delete_card_index = i
                st.rerun()

            st.write("---")

    if st.button("+ Add Card"):
        st.session_state.new_card_mode = True
        st.rerun()

    if st.button("Start Quiz"):
        st.session_state.quiz_mode = True
        st.rerun()

    if st.button("Back to Decks"):
        st.session_state.selected_deck = None
        st.rerun()
