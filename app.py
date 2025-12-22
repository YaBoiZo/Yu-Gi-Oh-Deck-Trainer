import streamlit as st
from PIL import Image
import numpy as np
import json
import os
import base64
from io import BytesIO
import random
import requests

DECKS_FILE = "decks.json"
CARD_DB_FILE = "cards_db.json"  # local cache for searched cards


# ---------------------------
# Page config + styling
# ---------------------------
st.set_page_config(
    page_title="Yu-Gi-Oh Deck Trainer",
    page_icon="🃏",
    layout="wide"
)

st.markdown("""
<style>
:root{
  --bg0:#0b0b10;
  --panel: rgba(255,255,255,0.04);
  --border: rgba(255,255,255,0.08);
  --text: rgba(255,255,255,0.92);
  --muted: rgba(255,255,255,0.70);

  --purple:#b86bff;
  --purple2:#7a2cff;
  --gold:#f3c969;
  --gold2:#caa24a;
}

.block-container { padding-top: 1.0rem; padding-bottom: 2rem; }

/* Buttons */
div.stButton > button {
  border-radius: 14px;
  padding: 0.55rem 0.9rem;
  border: 1px solid var(--border);
  background: rgba(255,255,255,0.03);
}
div.stButton > button:hover {
  border-color: rgba(184,107,255,0.55);
  box-shadow: 0 0 0 2px rgba(184,107,255,0.12) inset;
}

/* Sidebar polish */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, rgba(184,107,255,0.10), rgba(243,201,105,0.06));
  border-right: 1px solid var(--border);
}
section[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }

/* Tiles / panels */
.ygo-panel {
  border: 1px solid var(--border);
  border-radius: 18px;
  padding: 14px;
  background: var(--panel);
  backdrop-filter: blur(10px);
}
.ygo-chip {
  display:inline-block;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: rgba(255,255,255,0.03);
  color: var(--muted);
  font-size: 12px;
  margin-right: 6px;
}
.ygo-title {
  font-weight: 800;
  letter-spacing: 0.3px;
}
.ygo-accent {
  background: linear-gradient(90deg, var(--purple), var(--gold));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
hr { border: none; border-top: 1px solid var(--border); margin: 14px 0; }

/* Always-open match list */
.match-list {
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 10px;
  background: rgba(0,0,0,0.15);
  max-height: 320px;
  overflow-y: auto;
}

/* Smaller card tiles */
.card-tile {
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 10px;
  background: rgba(255,255,255,0.03);
}
.card-name { font-weight: 700; font-size: 14px; }
.card-meta { color: var(--muted); font-size: 12px; }
.card-desc { color: var(--muted); font-size: 12px; }
</style>
""", unsafe_allow_html=True)


# ======================================================
#  IMAGE HELPERS
# ======================================================

def crop_artwork_area(full_image: Image.Image) -> Image.Image:
    img_np = np.array(full_image)
    h, w, _ = img_np.shape

    left = int(w * 0.13)
    right = int(w * 0.87)
    top = int(h * 0.19)
    bottom = int(h * 0.60)

    cropped = img_np[top:bottom, left:right]
    return Image.fromarray(cropped)


def pil_to_bytes(img: Image.Image) -> bytes:
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ======================================================
#  STORAGE HELPERS (SAVE/LOAD DECKS)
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
        deck_copy = {"name": deck["name"], "cards": []}
        for c in deck["cards"]:
            deck_copy["cards"].append({
                "name": c.get("name"),
                "description": c.get("description"),
                "image": encode_image(c.get("image")),
                "full_image": encode_image(c.get("full_image")),
                "type": c.get("type"),
                "atk": c.get("atk"),
                "def": c.get("def"),
                "level": c.get("level"),
                "race": c.get("race"),
                "attribute": c.get("attribute"),
                "id": c.get("id"),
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
        for c in d.get("cards", []):
            deck_obj["cards"].append({
                "name": c.get("name"),
                "description": c.get("description"),
                "image": decode_image(c.get("image")),
                "full_image": decode_image(c.get("full_image")),
                "type": c.get("type"),
                "atk": c.get("atk"),
                "def": c.get("def"),
                "level": c.get("level"),
                "race": c.get("race"),
                "attribute": c.get("attribute"),
                "id": c.get("id"),
            })
        decks.append(deck_obj)
    return decks


# ======================================================
#  CARD DATABASE (LOCAL + API)
# ======================================================

def load_card_db():
    if not os.path.exists(CARD_DB_FILE):
        return {}
    with open(CARD_DB_FILE, "r") as f:
        return json.load(f)


def save_card_db(card_db):
    with open(CARD_DB_FILE, "w") as f:
        json.dump(card_db, f)


def search_card_db_local(card_db, query):
    q = query.lower().strip()
    if not q:
        return []
    results = []
    for name, data in card_db.items():
        if q in name.lower():
            results.append({"name": name, **data})
    return results


def fetch_cards_from_api(query):
    url = "https://db.ygoprodeck.com/api/v7/cardinfo.php"
    try:
        resp = requests.get(url, params={"fname": query, "num": 30, "offset": 0}, timeout=7)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", [])
    except Exception:
        return []


def convert_api_card_to_db_entry(api_card):
    name = api_card.get("name")
    desc = api_card.get("desc")
    card_images = api_card.get("card_images", [])
    image_url = card_images[0]["image_url"] if card_images else None

    return name, {
        "description": desc,
        "image_url": image_url,
        "type": api_card.get("type"),
        "atk": api_card.get("atk"),
        "def": api_card.get("def"),
        "level": api_card.get("level"),
        "race": api_card.get("race"),
        "attribute": api_card.get("attribute"),
        "id": api_card.get("id"),
    }


def download_image_to_bytes(url: str | None) -> bytes | None:
    if not url:
        return None
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.content
    except Exception:
        return None


def ensure_card_in_local_db(card_db, query):
    local = search_card_db_local(card_db, query)
    if local:
        return local

    api_cards = fetch_cards_from_api(query)
    results = []
    for ac in api_cards:
        name, entry = convert_api_card_to_db_entry(ac)
        card_db[name] = entry
        results.append({"name": name, **entry})

    if results:
        save_card_db(card_db)

    return results


# ======================================================
#  SESSION INIT
# ======================================================

if "decks" not in st.session_state:
    st.session_state.decks = load_decks_from_file()

if "card_db" not in st.session_state:
    st.session_state.card_db = load_card_db()

if "selected_deck" not in st.session_state:
    st.session_state.selected_deck = None

if "new_deck_mode" not in st.session_state:
    st.session_state.new_deck_mode = False

if "page" not in st.session_state:
    st.session_state.page = "Decks"  # Decks | Add Card | Quiz

if "quiz_mode" not in st.session_state:
    st.session_state.quiz_mode = False

if "quiz_type" not in st.session_state:
    st.session_state.quiz_type = "Image → Name"

if "quiz_card_index" not in st.session_state:
    st.session_state.quiz_card_index = None

if "edit_card_mode" not in st.session_state:
    st.session_state.edit_card_mode = False

if "delete_card_mode" not in st.session_state:
    st.session_state.delete_card_mode = False

if "edit_card_index" not in st.session_state:
    st.session_state.edit_card_index = None

if "delete_card_index" not in st.session_state:
    st.session_state.delete_card_index = None

# Add-card UX state
if "add_search_query" not in st.session_state:
    st.session_state.add_search_query = ""

if "add_search_matches" not in st.session_state:
    st.session_state.add_search_matches = []

if "add_selected_name" not in st.session_state:
    st.session_state.add_selected_name = None


# ======================================================
#  SIDEBAR NAV
# ======================================================

with st.sidebar:
    st.markdown("## <span class='ygo-title ygo-accent'>Deck Trainer</span>", unsafe_allow_html=True)

    if st.session_state.selected_deck:
        st.markdown(f"<div class='ygo-chip'>Active Deck</div> <b>{st.session_state.selected_deck}</b>", unsafe_allow_html=True)
    else:
        st.caption("Select a deck to begin.")

    st.write("")

    st.session_state.page = st.radio(
        "Navigation",
        ["Decks", "Add Card", "Quiz"],
        index=["Decks", "Add Card", "Quiz"].index(st.session_state.page),
        label_visibility="collapsed"
    )

    st.write("")
    st.markdown("<hr/>", unsafe_allow_html=True)

    if st.button("+ Create Deck", use_container_width=True):
        st.session_state.new_deck_mode = True
        st.session_state.page = "Decks"
        st.rerun()

    if st.button("Back to Decks", use_container_width=True):
        st.session_state.selected_deck = None
        st.session_state.page = "Decks"
        st.rerun()


# ======================================================
#  HEADER
# ======================================================
st.markdown("### <span class='ygo-accent'>Yu-Gi-Oh Deck Trainer</span>", unsafe_allow_html=True)


# ======================================================
#  MODE: CREATE NEW DECK
# ======================================================
if st.session_state.new_deck_mode:
    st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
    st.subheader("Create New Deck")

    with st.form("new_deck_form", clear_on_submit=True):
        name = st.text_input("Deck Name")

        c1, c2 = st.columns(2)
        create = c1.form_submit_button("Create")
        cancel = c2.form_submit_button("Cancel")

        if create and name.strip():
            st.session_state.decks.append({"name": name.strip(), "cards": []})
            save_decks_to_file(st.session_state.decks)
            st.session_state.new_deck_mode = False
            st.rerun()

        if cancel:
            st.session_state.new_deck_mode = False
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()


# ======================================================
#  PAGE: DECKS
# ======================================================
if st.session_state.page == "Decks":
    st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
    st.subheader("Your Decks")

    cols = st.columns(3)
    for i, deck in enumerate(st.session_state.decks):
        with cols[i % 3]:
            count = len(deck.get("cards", []))
            label = f"{deck['name']} ({count})"
            if st.button(label, key=f"deck_{i}", use_container_width=True):
                st.session_state.selected_deck = deck["name"]
                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.selected_deck:
        st.write("")
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.subheader("Cards")

        deck = next(d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck)
        cards = deck["cards"]

        if not cards:
            st.info("No cards yet. Go to **Add Card** in the sidebar.")
        else:
            cols = st.columns(3)
            for i, card in enumerate(cards):
                with cols[i % 3]:
                    st.markdown("<div class='card-tile'>", unsafe_allow_html=True)

                    if card.get("image"):
                        st.image(card["image"], width=190)

                    st.markdown(f"<div class='card-name'>{card.get('name','(Unnamed)')}</div>", unsafe_allow_html=True)

                    meta = []
                    if card.get("attribute"):
                        meta.append(card["attribute"])
                    if card.get("race"):
                        meta.append(card["race"])
                    if card.get("type"):
                        meta.append(card["type"])
                    if meta:
                        st.markdown(f"<div class='card-meta'>{' • '.join(meta)}</div>", unsafe_allow_html=True)

                    desc = card.get("description") or ""
                    if desc:
                        short = (desc[:85] + "...") if len(desc) > 85 else desc
                        st.markdown(f"<div class='card-desc'>{short}</div>", unsafe_allow_html=True)

                    c1, c2 = st.columns(2)
                    if c1.button("Edit", key=f"edit_{i}"):
                        st.session_state.edit_card_mode = True
                        st.session_state.edit_card_index = i
                        st.rerun()
                    if c2.button("Delete", key=f"delete_{i}"):
                        st.session_state.delete_card_mode = True
                        st.session_state.delete_card_index = i
                        st.rerun()

                    st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)


# ======================================================
#  PAGE: ADD CARD
# ======================================================
elif st.session_state.page == "Add Card":
    if not st.session_state.selected_deck:
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.info("Pick a deck first (go to **Decks**).")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    deck = next(d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck)

    st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
    st.subheader("Add Card (Search → Preview → Confirm)")

    left, right = st.columns([1, 1])

    with left:
        st.write("#### 1) Type a card name")
        q = st.text_input("Search", value=st.session_state.add_search_query, placeholder="e.g. dark magician")

        c1, c2 = st.columns(2)
        do_search = c1.button("Find")
        clear = c2.button("Clear")

        if clear:
            st.session_state.add_search_query = ""
            st.session_state.add_search_matches = []
            st.session_state.add_selected_name = None
            st.rerun()

        if do_search:
            st.session_state.add_search_query = q
            matches = ensure_card_in_local_db(st.session_state.card_db, q)
            st.session_state.add_search_matches = matches
            st.session_state.add_selected_name = matches[0]["name"] if matches else None
            st.rerun()

        st.write("#### 2) Pick the match (always open)")
        matches = st.session_state.add_search_matches
        if matches:
            names = [m["name"] for m in matches]
            show_count = min(10, len(names))
            visible_names = names[:show_count]

            st.markdown('<div class="match-list">', unsafe_allow_html=True)
            picked = st.radio(
                "Matches",
                visible_names,
                index=0 if st.session_state.add_selected_name in visible_names else 0,
                label_visibility="collapsed",
                key="match_picker"
            )
            st.markdown('</div>', unsafe_allow_html=True)

            st.session_state.add_selected_name = picked

            if len(names) > 10:
                with st.expander(f"More results ({len(names) - 10})"):
                    extra = st.selectbox("More matches", names[10:], key="more_matches_select")
                    if st.button("Select this match", key="select_extra"):
                        st.session_state.add_selected_name = extra
                        st.rerun()
        else:
            st.caption("Type a few letters and press **Find**.")

    with right:
        st.write("#### Preview")
        sel_name = st.session_state.add_selected_name
        selected_obj = None
        if sel_name:
            for m in st.session_state.add_search_matches:
                if m["name"] == sel_name:
                    selected_obj = m
                    break

        if not selected_obj:
            st.caption("Select a card to preview it here.")
            st.markdown("</div>", unsafe_allow_html=True)
            st.stop()

        img_url = selected_obj.get("image_url")
        img_bytes = download_image_to_bytes(img_url)
        art_bytes = None
        full_bytes = img_bytes

        if img_bytes:
            try:
                full_img = Image.open(BytesIO(img_bytes)).convert("RGB")
                art_img = crop_artwork_area(full_img)
                art_bytes = pil_to_bytes(art_img)
            except Exception:
                art_bytes = img_bytes

        if art_bytes:
            st.image(art_bytes, width=240)

        st.markdown(f"**Name:** {selected_obj.get('name')}")
        st.caption(f"Type: {selected_obj.get('type') or '-'}")
        st.caption(f"ATK/DEF: {selected_obj.get('atk', '-')}/{selected_obj.get('def', '-')}")
        st.caption(f"Level: {selected_obj.get('level', '-')}")
        st.caption(f"Race/Attr: {selected_obj.get('race', '-')}/{selected_obj.get('attribute', '-')}")

        with st.expander("Description", expanded=True):
            st.write(selected_obj.get("description") or "(No description)")

        if st.button("Confirm Add to Deck", use_container_width=True):
            deck["cards"].append({
                "name": selected_obj.get("name"),
                "description": selected_obj.get("description"),
                "image": art_bytes,
                "full_image": full_bytes,
                "type": selected_obj.get("type"),
                "atk": selected_obj.get("atk"),
                "def": selected_obj.get("def"),
                "level": selected_obj.get("level"),
                "race": selected_obj.get("race"),
                "attribute": selected_obj.get("attribute"),
                "id": selected_obj.get("id"),
            })
            save_decks_to_file(st.session_state.decks)
            st.success("Added to deck.")
            st.session_state.add_search_matches = []
            st.session_state.add_selected_name = None
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)


# ======================================================
#  PAGE: QUIZ
# ======================================================
elif st.session_state.page == "Quiz":
    if not st.session_state.selected_deck:
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.info("Pick a deck first (go to **Decks**).")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    deck = next(d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck)

    st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
    st.subheader("Quiz")

    if len(deck["cards"]) < 4:
        st.info("You need at least 4 cards in this deck for quiz mode.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    st.session_state.quiz_type = st.selectbox(
        "Quiz Type",
        ["Image → Name", "Description → Name"],
        index=0 if st.session_state.quiz_type == "Image → Name" else 1
    )

    if st.session_state.quiz_card_index is None:
        st.session_state.quiz_card_index = random.randrange(len(deck["cards"]))

    card = deck["cards"][st.session_state.quiz_card_index]

    all_indices = list(range(len(deck["cards"])))
    all_indices.remove(st.session_state.quiz_card_index)
    wrong_indices = random.sample(all_indices, 3)
    choice_indices = wrong_indices + [st.session_state.quiz_card_index]
    random.shuffle(choice_indices)

    choices = [deck["cards"][i]["name"] for i in choice_indices]

    if st.session_state.quiz_type == "Image → Name":
        st.write("Which card is this?")
        if card.get("image"):
            st.image(card["image"], width=260)
        else:
            st.caption("No artwork saved for this card.")
    else:
        st.write("Which card has this effect?")
        st.info(card.get("description") or "(No description saved)")

    picked = st.radio("Choose:", choices, key="quiz_choice")

    c1, c2, c3 = st.columns(3)
    if c1.button("Submit"):
        if picked == card["name"]:
            st.success("Correct!")
        else:
            st.error(f"Wrong — correct answer: {card['name']}")

    if c2.button("Next"):
        st.session_state.quiz_card_index = None
        st.rerun()

    if c3.button("Reset"):
        st.session_state.quiz_card_index = None
        st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
