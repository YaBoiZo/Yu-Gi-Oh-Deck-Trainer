import streamlit as st

st.title("Yu-Gi-Oh Deck Trainer")

# Initialize session state variables
if "selected_deck" not in st.session_state:
    st.session_state.selected_deck = None

if "decks" not in st.session_state:
    st.session_state.decks = []

if "new_deck_mode" not in st.session_state:
    st.session_state.new_deck_mode = False

if "new_card_mode" not in st.session_state:
    st.session_state.new_card_mode = False

if "edit_card_mode" not in st.session_state:
    st.session_state.edit_card_mode = False

if "edit_card_index" not in st.session_state:
    st.session_state.edit_card_index = None

if "delete_card_mode" not in st.session_state:
    st.session_state.delete_card_mode = False

if "delete_card_index" not in st.session_state:
    st.session_state.delete_card_index = None


# -----------------------------------
# MODE 1: CREATE NEW DECK
# -----------------------------------
if st.session_state.new_deck_mode:

    with st.form("new_deck_form", clear_on_submit=True):
        st.write("### Enter Deck Name:")
        new_name = st.text_input("Deck Name")

        submit = st.form_submit_button("Create Deck")
        cancel = st.form_submit_button("Cancel")

        if submit and new_name.strip():
            st.session_state.decks.append({
                "name": new_name.strip(),
                "cards": []
            })
            st.session_state.new_deck_mode = False
            st.rerun()

        if cancel:
            st.session_state.new_deck_mode = False
            st.rerun()



# -----------------------------------
# MODE 2: DECK LIST
# -----------------------------------
elif st.session_state.selected_deck is None:

    if st.button("+ New Deck"):
        st.session_state.new_deck_mode = True
        st.rerun()

    st.write("### Your Decks:")
    for i, deck in enumerate(st.session_state.decks):
        if st.button(deck["name"], key=f"deck_{i}"):
            st.session_state.selected_deck = deck["name"]
            st.rerun()



# -----------------------------------
# MODE 3: INSIDE A DECK
# -----------------------------------
else:

    st.header(st.session_state.selected_deck)

    # Find current deck object
    current_deck = next(
        d for d in st.session_state.decks
        if d["name"] == st.session_state.selected_deck
    )

    st.subheader("Cards in this deck:")



    # --------------------------
    # MODE 3-A: EDIT CARD MODE
    # --------------------------
    if st.session_state.edit_card_mode:
        st.subheader("Edit Card")

        card_to_edit = current_deck["cards"][st.session_state.edit_card_index]

        with st.form("edit_card_form", clear_on_submit=True):

            new_name = st.text_input("Card Name", value=card_to_edit["name"])
            new_description = st.text_area("Card Description", value=card_to_edit["description"])
            new_image = st.file_uploader("Upload New Image", type=["jpg","jpeg","png"])

            save_edit = st.form_submit_button("Save Changes")
            cancel_edit = st.form_submit_button("Cancel")

            if save_edit:
                card_to_edit["name"] = new_name
                card_to_edit["description"] = new_description

                if new_image:
                    card_to_edit["image"] = new_image.read()

                st.session_state.edit_card_mode = False
                st.session_state.edit_card_index = None
                st.rerun()

            if cancel_edit:
                st.session_state.edit_card_mode = False
                st.session_state.edit_card_index = None
                st.rerun()
    
    # MODE 3-A-2: DELETE CONFIRMATION
    elif st.session_state.delete_card_mode:
        st.subheader("Delete Card")

        card_to_delete = current_deck["cards"][st.session_state.delete_card_index]
        st.warning(f"Are you sure you want to delete **{card_to_delete['name']}**?")

        col1, col2 = st.columns(2)

        with col1:
            confirm_delete = st.button("Yes, Delete")
        
        with col2:
            cancel_delete = st.button("Cancel")
        
        if confirm_delete:
            # A-4 will delete the card here
            del current_deck["cards"][st.session_state.delete_card_index]

            # Reset delete mode
            st.session_state.delete_card_mode = False
            st.session_state.delete_card_index = None

            st.rerun()

        if cancel_delete:
            st.session_state.delete_card_mode = False
            st.session_state.delete_card_index = None
            st.rerun()



    # --------------------------
    # MODE 3-B: NEW CARD MODE
    # --------------------------
    elif st.session_state.new_card_mode:

        st.subheader("Add New Card")

        with st.form("new_card_form", clear_on_submit=True):
            card_name = st.text_input("Card Name")
            card_description = st.text_area("Card Description")
            card_image = st.file_uploader("Upload Card Image", type=["jpg","jpeg","png"])

            submit_card = st.form_submit_button("Save Card")
            cancel_card = st.form_submit_button("Cancel")

            if submit_card:
                current_deck["cards"].append({
                    "name": card_name,
                    "description": card_description,
                    "image": card_image.read() if card_image else None
                })

                st.session_state.new_card_mode = False
                st.rerun()

            if cancel_card:
                st.session_state.new_card_mode = False
                st.rerun()



    # --------------------------
    # MODE 3-C: NORMAL DECK VIEW
    # --------------------------
    else:

        # Show cards
        if len(current_deck["cards"]) == 0:
            st.info("No cards yet. Add one!")
        else:
            for index, card in enumerate(current_deck["cards"]):
                st.write(f"**{card['name']}**")
                st.write(card["description"])

                if card["image"]:
                    st.image(card["image"], width=200)

                st.write("---")

                if st.button("Edit Card", key=f"edit_{index}"):
                    st.session_state.edit_card_mode = True
                    st.session_state.edit_card_index = index
                    st.session_state.new_card_mode = False
                    st.rerun()
                
                if st.button("Delete Card", key=f"delete_{index}"):
                    st.session_state.delete_card_mode = True
                    st.session_state.delete_card_index = index
                    st.session_state.edit_card_mode = False
                    st.session_state.new_card_mode = False
                    st.rerun()



        # Add card
        if st.button("+ Add New Card"):
            st.session_state.new_card_mode = True
            st.rerun()

        # Back to deck list
        if st.button("Back"):
            st.session_state.selected_deck = None
            st.rerun()
