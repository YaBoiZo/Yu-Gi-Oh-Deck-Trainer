import sys
if sys.version_info < (3, 10):
    raise RuntimeError("This application requires Python 3.10 or newer. Please upgrade your Python interpreter.")

import streamlit as st
from PIL import Image
import numpy as np
import json
import os
import base64
from io import BytesIO
import random
import requests
import html
from urllib.parse import quote_plus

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
    /* Hover delete button placed top-right of card tile */
    .card-tile { position: relative; }
    .card-tile .delete-x { position: absolute; top:8px; right:8px; background: rgba(255,255,255,0.02); border-radius: 8px; padding:2px 6px; display:none; cursor:pointer; }
    .card-tile:hover .delete-x { display:block; }
    /* overlay buttons shown on hover (Info / Edit / Delete / Fullscreen-like) */
    .card-overlay { position: absolute; top:8px; right:8px; display:flex; gap:6px; }
    .card-overlay .overlay-btn { background: rgba(0,0,0,0.45); color: #fff; padding:6px 8px; border-radius:8px; text-decoration:none; font-size:12px; }
    .card-overlay { display:none; }
    .card-tile:hover .card-overlay { display:flex; }
    /* overlay buttons as native buttons (avoid anchor behavior) */
    .card-overlay .overlay-btn { border: none; cursor: pointer; }

    /* Modal overlay styles for in-app popups */
    .modal-overlay { position: fixed; inset: 0; display:flex; align-items:center; justify-content:center; background: rgba(0,0,0,0.45); z-index:9999; }
    .modal-box { background: rgba(11,11,16,0.9); border-radius: 12px; padding: 18px; max-width: 90%; max-height: 90%; overflow:auto; box-shadow: 0 8px 32px rgba(0,0,0,0.6); }
    .modal-box.transparent { background: rgba(255,255,255,0.08); backdrop-filter: blur(8px); }
    .modal-close { position: absolute; top: 18px; right: 18px; background: rgba(0,0,0,0.5); color:#fff; border-radius:8px; padding:6px 10px; border:none; cursor:pointer; }
    .modal-image { max-width: 90vw; max-height: 85vh; border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

# Header polish: larger banner
st.markdown("""
<div style='display:flex; align-items:center; gap:16px; margin-bottom:12px;'>
    <div style='width:56px; height:56px; border-radius:12px; background:linear-gradient(90deg,#b86bff,#f3c969); display:flex; align-items:center; justify-content:center; font-size:28px;'>🃏</div>
    <div>
        <div style='font-size:18px; font-weight:800;'>Yu-Gi-Oh Deck Trainer — Professional</div>
        <div style='font-size:12px; color:rgba(255,255,255,0.7);'>Practice decks, build efficiently, and quiz yourself.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# Floating popup for card info: keep a hidden container and CSS only (JS removed to avoid rendering as page text)
st.markdown("""
<style>
.card-popup { display:none; }
</style>
<div id='cardPopup' class='card-popup' aria-hidden='true'></div>
""", unsafe_allow_html=True)

# --- Handle URL query params for overlay actions (Info/Edit/Delete/Fullscreen)
# Use the modern `st.query_params` API.
try:
    qp = st.query_params
except Exception:
    # If st.query_params isn't available for some reason, fall back to empty dict.
    qp = {}

# compute a simple signature to avoid re-processing the same query params repeatedly
def _qp_signature(qpdict):
    try:
        return tuple(sorted((k, tuple(v)) for k, v in (qpdict.items() if isinstance(qpdict, dict) else {})))
    except Exception:
        return None

qp_sig = _qp_signature(qp) if qp else None
# avoid re-processing the same query params repeatedly
if qp_sig and st.session_state.get('_last_query_sig') == qp_sig:
    qp = {}

if qp:
    action = qp.get('action', [None])[0]
    deck_q = qp.get('deck', [None])[0]
    idx_q = qp.get('idx', [None])[0]
    try:
        idx_q = int(idx_q) if idx_q is not None else None
    except Exception:
        idx_q = None

    if action and deck_q:
        # normalize deck name (URL-decoded by Streamlit)
        deck_name = deck_q
        # find deck and validate index
        deck_obj = None
        for d in st.session_state.get('decks', []):
            if d['name'] == deck_name:
                deck_obj = d
                break

        if deck_obj is not None and idx_q is not None and 0 <= idx_q < len(deck_obj.get('cards', [])):
            if action == 'info':
                # set a modal context for in-app popup (transparent box)
                st.session_state['modal'] = {'type': 'info', 'deck': deck_name, 'index': idx_q}
            elif action == 'edit':
                st.session_state.edit_card_mode = True
                st.session_state.edit_card_context = {'deck': deck_name, 'index': idx_q}
            elif action == 'delete':
                # show confirmation modal inside the app
                st.session_state['modal'] = {'type': 'delete', 'deck': deck_name, 'index': idx_q}
            elif action == 'confirm_delete':
                # perform deletion and clear modal
                deck_obj['cards'].pop(idx_q)
                save_decks_to_file(st.session_state.decks)
                # clear any modal state and show feedback
                st.session_state['modal'] = None
                st.success('Deleted.')
            elif action == 'fullscreen':
                # set a modal for fullscreen image
                img_bytes = deck_obj['cards'][idx_q].get('full_image') or deck_obj['cards'][idx_q].get('image')
                st.session_state['modal'] = {'type': 'fullscreen', 'deck': deck_name, 'index': idx_q, 'image': img_bytes}

    # clear params and rerun.
        try:
            # Clear query params so modal state isn't replayed repeatedly
            # clear query parameters; use modern API if available
            try:
                if hasattr(st, 'set_query_params'):
                    st.set_query_params()
            except Exception:
                pass
            # Also update signature so we don't reprocess same params repeatedly
            if qp_sig:
                try:
                    st.session_state['_last_query_sig'] = qp_sig
                except Exception:
                    pass
        except Exception:
            pass

    # trigger rerun (safe fallback)
        try:
            if hasattr(st, 'experimental_rerun'):
                st.experimental_rerun()
            elif hasattr(st, 'rerun'):
                st.rerun()
            else:
                raise SystemExit
        except Exception:
            raise SystemExit



# ======================================================
#  IMAGE HELPERS
# ======================================================

def crop_artwork_area(full_image: Image.Image) -> Image.Image:
    # ensure image is RGB (guard against grayscale or palette images)
    try:
        full_image = full_image.convert("RGB")
    except Exception:
        pass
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

# On-startup: refresh card DB with some common/popular queries and existing deck card names
def refresh_card_db_on_startup(force=False):
    # Run only once per session unless forced
    if st.session_state.get("card_db_refreshed") and not force:
        return
    common_queries = ["blue-eyes", "dark magician", "red-eyes", "exodia", "kaiba"]
    # include any card names already in decks to ensure local cache has their latest data
    for d in st.session_state.get("decks", []):
        for c in d.get("cards", []):
            if c.get("name"):
                common_queries.append(c.get("name"))

    card_db = st.session_state.get("card_db", {})
    for q in common_queries:
        try:
            results = fetch_cards_from_api(q)
            for ac in results:
                name, entry = convert_api_card_to_db_entry(ac)
                card_db[name] = entry
        except Exception:
            continue

    st.session_state.card_db = card_db
    save_card_db(card_db)
    st.session_state.card_db_refreshed = True

# Call startup refresh (non-blocking minimal fetches)
refresh_card_db_on_startup()


# Safe rerun helper for different Streamlit versions
def safe_rerun():
    """Attempt to trigger a Streamlit rerun in a backward/forward-compatible way.

    Uses st.experimental_rerun if available, otherwise tries st.experimental_rerun from runtime
    or st.experimental_rerun replacement via st._rerun or raises SystemExit as a last resort.
    """
    try:
        # preferred (older versions)
        if hasattr(st, "experimental_rerun"):
            return st.experimental_rerun()
        # newer versions provide rerun from runtime.scriptrunner
        if hasattr(st, "rerun"):
            return st.rerun()
    except Exception:
        pass
    # last resort: raise SystemExit to stop execution and let Streamlit refresh
    raise SystemExit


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

    # Sidebar navigation: removed the separate 'Add Card' page — Add Card UI is embedded in Decks
    nav_items = ["Decks", "Quiz"]
    if st.session_state.page not in nav_items:
        st.session_state.page = "Decks"
    st.session_state.page = st.radio(
        "Navigation",
        nav_items,
        index=nav_items.index(st.session_state.page),
        label_visibility="collapsed"
    )

    st.write("")
    st.markdown("<hr/>", unsafe_allow_html=True)

    if st.button("+ Create Deck", use_container_width=True):
        st.session_state.new_deck_mode = True
        st.session_state.page = "Decks"
        safe_rerun()

    if st.button("Refresh All Cards (quick)", use_container_width=True):
        # quick refresh: fetch a few common prefixes to expand the local DB
        prefixes = ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z"]
        card_db = st.session_state.get("card_db", {})
        for p in prefixes[:8]:  # limit how many prefixes we fetch in quick mode
            results = fetch_cards_from_api(p)
            for ac in results:
                name, entry = convert_api_card_to_db_entry(ac)
                card_db[name] = entry
        st.session_state.card_db = card_db
        save_card_db(card_db)
        st.success("Refreshed card DB (partial).")

    if st.button("Back to Decks", use_container_width=True):
        st.session_state.selected_deck = None
        st.session_state.page = "Decks"
        safe_rerun()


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
            safe_rerun()

        if cancel:
            st.session_state.new_deck_mode = False
            safe_rerun()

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
                safe_rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.selected_deck:
        st.write("")
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.subheader("Cards")

        deck = next((d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck), None)
        if deck is None:
            st.warning("Selected deck not found. It may have been deleted.")
            st.session_state.selected_deck = None
            safe_rerun()
        deck_key = deck["name"].replace(" ", "_")
        cards = deck["cards"]
        # create list of (original_index, card) and sort for display alphabetically by name
        indexed_cards = list(enumerate(cards))
        try:
            indexed_cards.sort(key=lambda t: (t[1].get("name") or "").lower())
        except Exception:
            pass

        # Server-side fallback info panel (used when client JS popup is unavailable)
        popup_ctx = st.session_state.get("card_popup")
        # Server-side fullscreen panel (triggered by overlay Fullscreen)
        fs = st.session_state.get("card_fullscreen")
        if fs and fs.get("deck") == st.session_state.selected_deck:
            fi = fs.get("index")
            if fi is not None and 0 <= fi < len(cards):
                fc = cards[fi]
                st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
                st.markdown(f"### {html.escape(str(fc.get('name','')))}")
                if fs.get("image"):
                    st.image(fs.get("image"), use_column_width=True)
                c1, c2 = st.columns([1, 3])
                with c2:
                    st.write(fc.get("description") or "(No description)")
                if st.button("Close Fullscreen", key=f"close_fullscreen_{deck_key}"):
                    del st.session_state["card_fullscreen"]
                    safe_rerun()
                st.markdown("</div>", unsafe_allow_html=True)

        if popup_ctx and popup_ctx.get("deck") == st.session_state.selected_deck:
            pi = popup_ctx.get("index")
            if pi is not None and 0 <= pi < len(cards):
                pc = cards[pi]
                st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
                c1, c2 = st.columns([1, 2])
                with c1:
                    if pc.get("image"):
                        st.image(pc.get("image"), width=200)
                with c2:
                    st.markdown(f"### {html.escape(str(pc.get('name','')))}")
                    st.caption(f"{html.escape(' • '.join([str(pc.get('attribute') or ''), str(pc.get('race') or ''), str(pc.get('type') or '')]).strip(' • '))}")
                    st.write(pc.get("description") or "(No description)")
                    if st.button("Close", key=f"close_popup_{deck_key}"):
                        del st.session_state["card_popup"]
                        safe_rerun()
                st.markdown("</div>", unsafe_allow_html=True)

        # In-app modal handling (uses st.session_state['modal'])
        modal = st.session_state.get('modal')
        if modal and modal.get('deck') == st.session_state.selected_deck:
            mtype = modal.get('type')
            midx = modal.get('index')
            if mtype == 'fullscreen':
                # render a centered modal with a larger image (~2x)
                img_bytes = modal.get('image')
                if img_bytes:
                    # use HTML modal for large image
                    img_b64 = base64.b64encode(img_bytes).decode()
                    st.markdown(f"<div class='modal-overlay'><div class='modal-box'><button class='modal-close' onclick=\"window.location.search='';\">✕</button><img class='modal-image' src='data:image/png;base64,{img_b64}' style='width:900px; height:auto;'/></div></div>", unsafe_allow_html=True)
                else:
                    st.info("No image available.")

            elif mtype == 'info':
                if 0 <= midx < len(cards):
                    info_card = cards[midx]
                    img_b64 = ''
                    if info_card.get('image'):
                        try:
                            img_b64 = base64.b64encode(info_card.get('image')).decode()
                        except Exception:
                            img_b64 = ''
                    # transparent modal (25% white-ish) with details
                    st.markdown(
                        f"<div class='modal-overlay'><div class='modal-box transparent'><button class='modal-close' onclick=\"window.location.search='';\">✕</button><div style='display:flex; gap:16px; align-items:flex-start;'><div>" +
                        (f"<img src='data:image/png;base64,{img_b64}' width='240'/>" if img_b64 else "") +
                        f"</div><div style='max-width:640px; color:var(--muted)'><h3>{html.escape(str(info_card.get('name') or ''))}</h3><p>{html.escape(str(info_card.get('description') or '(No description)'))}</p><p>Type: {html.escape(str(info_card.get('type') or '-'))}</p><p>ATK/DEF: {html.escape(str(info_card.get('atk') or '-'))}/{html.escape(str(info_card.get('def') or '-'))}</p></div></div></div></div>",
                        unsafe_allow_html=True
                    )

            elif mtype == 'delete':
                if 0 <= midx < len(cards):
                    dc = cards[midx]
                    st.markdown(f"<div class='modal-overlay'><div class='modal-box'><h3>Delete</h3><p>Delete '{html.escape(str(dc.get('name') or ''))}'?</p><div style='display:flex; gap:12px;'><button onclick=\"window.location.search='?action=confirm_delete&deck={quote_plus(deck['name'])}&idx={midx}';\">Confirm Delete</button><button onclick=\"window.location.search='';\">Cancel</button></div></div></div>", unsafe_allow_html=True)

        if not cards:
            st.info("No cards yet. Use the Add Card panel below to add cards.")
        else:
            # pagination for deck card grid (5 cols x 5 rows)
            page_key = f"deck_page_{deck_key}"
            page = st.session_state.get(page_key, 0)
            page_size = 25
            total_pages = max(1, (len(cards) + page_size - 1) // page_size)
            page = max(0, min(page, total_pages - 1))
            st.session_state[page_key] = page

            pcol1, pcol2, pcol3 = st.columns([1, 2, 1])
            with pcol1:
                if st.button("Prev", key=f"prev_{deck_key}") and page > 0:
                    st.session_state[page_key] = page - 1
                    safe_rerun()
            with pcol2:
                st.markdown(f"**Page {page+1} / {total_pages}**")
            with pcol3:
                if st.button("Next", key=f"next_{deck_key}") and page + 1 < total_pages:
                    st.session_state[page_key] = page + 1
                    safe_rerun()

            start = page * page_size
            end = start + page_size
            page_indexed = indexed_cards[start:end]

            cols = st.columns(5)
            for idx, (orig_i, card) in enumerate(page_indexed):
                global_i = orig_i
                col = cols[idx % 5]
                with col:
                    # prepare tooltip data attributes (escape to avoid breaking HTML)
                    name_attr = html.escape(str(card.get("name", "")))
                    desc_attr = html.escape(str(card.get("description", "")))
                    meta_parts = []
                    if card.get("attribute"): meta_parts.append(card.get("attribute"))
                    if card.get("race"): meta_parts.append(card.get("race"))
                    if card.get("type"): meta_parts.append(card.get("type"))
                    meta_attr = html.escape(" • ".join([p for p in meta_parts if p]))
                    # prefer full_image for tile preview
                    image_bytes = card.get("full_image") or card.get("image")
                    b64img = ""
                    if image_bytes:
                        try:
                            b64img = base64.b64encode(image_bytes).decode()
                        except Exception:
                            b64img = ""

                    # overlay action links (uses query params handled by server)
                    deck_q = quote_plus(deck["name"])
                    # overlay buttons use JS to update query params without opening a new browser window
                    overlay_html = (
                        f"<div class='card-overlay'>"
                        f"<a class='overlay-btn' target='_self' href='?action=info&deck={deck_q}&idx={global_i}'>Info</a>"
                        f"<a class='overlay-btn' target='_self' href='?action=edit&deck={deck_q}&idx={global_i}'>Edit</a>"
                        f"<a class='overlay-btn' target='_self' href='?action=delete&deck={deck_q}&idx={global_i}'>Delete</a>"
                        f"<a class='overlay-btn' target='_self' href='?action=fullscreen&deck={deck_q}&idx={global_i}'>Fullscreen</a>"
                        f"</div>"
                    )

                    img_html = f"<img src='data:image/png;base64,{b64img}' style='width:160px; border-radius:8px;'/>" if b64img else ""
                    st.markdown(
                        f"<div class='card-tile' data-name='{name_attr}' data-desc='{desc_attr}' data-meta='{meta_attr}' data-img='data:image/png;base64,{b64img}'>" + overlay_html + img_html + "</div>",
                        unsafe_allow_html=True
                    )

                    # Action buttons below the tile (Edit / Delete / Info / Fullscreen) — accessible fallback
                    btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)
                    with btn_col1:
                        if st.button("Info", key=f"info_{deck_key}_{global_i}"):
                            st.session_state['modal'] = {'type': 'info', 'deck': deck['name'], 'index': global_i}
                            safe_rerun()
                    with btn_col2:
                        if st.button("Edit", key=f"edit_{deck_key}_{global_i}"):
                            st.session_state.edit_card_mode = True
                            st.session_state.edit_card_context = {"deck": deck["name"], "index": global_i}
                            safe_rerun()
                    with btn_col3:
                        if st.button("Delete", key=f"del_{deck_key}_{global_i}"):
                            st.session_state['modal'] = {'type': 'delete', 'deck': deck['name'], 'index': global_i}
                            safe_rerun()
                    with btn_col4:
                        if st.button("Fullscreen", key=f"fs_{deck_key}_{global_i}"):
                            img_bytes = card.get('full_image') or card.get('image')
                            st.session_state['modal'] = {'type': 'fullscreen', 'deck': deck['name'], 'index': global_i, 'image': img_bytes}
                            safe_rerun()

        # --- Edit card panel
        if st.session_state.edit_card_mode:
            ctx = st.session_state.get("edit_card_context") or {}
            if not ctx or ctx.get("deck") != st.session_state.selected_deck:
                st.warning("Selected card index is invalid or belongs to another deck.")
                st.session_state.edit_card_mode = False
                st.session_state.edit_card_context = None
            else:
                idx = ctx.get("index")
                if idx is None or idx < 0 or idx >= len(deck["cards"]):
                    st.warning("Selected card index is invalid.")
                    st.session_state.edit_card_mode = False
                    st.session_state.edit_card_context = None
                else:
                    card = deck["cards"][idx]
                    st.markdown("---")
                    st.subheader("Edit Card")
                    with st.form(f"edit_card_form_{deck_key}_{idx}"):
                        new_name = st.text_input("Name", value=card.get("name", ""))
                        new_desc = st.text_area("Description", value=card.get("description", ""))
                        c_save, c_cancel = st.columns(2)
                        save = c_save.form_submit_button("Save")
                        cancel = c_cancel.form_submit_button("Cancel")
                        if save:
                            card["name"] = new_name.strip()
                            card["description"] = new_desc
                            save_decks_to_file(st.session_state.decks)
                            st.success("Saved card.")
                            st.session_state.edit_card_mode = False
                            st.session_state.edit_card_context = None
                            safe_rerun()
                        if cancel:
                            st.session_state.edit_card_mode = False
                            st.session_state.edit_card_context = None
                            safe_rerun()

        # --- Delete confirmation
        if st.session_state.delete_card_mode:
            ctx = st.session_state.get("delete_card_context") or {}
            if not ctx or ctx.get("deck") != st.session_state.selected_deck:
                st.warning("Selected card index is invalid or belongs to another deck.")
                st.session_state.delete_card_mode = False
                st.session_state.delete_card_context = None
            else:
                idx = ctx.get("index")
                if idx is None or idx < 0 or idx >= len(deck["cards"]):
                    st.warning("Selected card index is invalid.")
                    st.session_state.delete_card_mode = False
                    st.session_state.delete_card_context = None
                else:
                    st.markdown("---")
                    st.warning(f"Delete card: {deck['cards'][idx].get('name','(unnamed)')} ? This cannot be undone.")
                    d1, d2 = st.columns(2)
                    if d1.button("Confirm Delete", key=f"confirm_delete_{deck_key}"):
                        deck["cards"].pop(idx)
                        save_decks_to_file(st.session_state.decks)
                        st.success("Deleted.")
                        st.session_state.delete_card_mode = False
                        st.session_state.delete_card_context = None
                        safe_rerun()
                    if d2.button("Cancel", key=f"cancel_delete_{deck_key}"):
                        st.session_state.delete_card_mode = False
                        st.session_state.delete_card_context = None
                        safe_rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        # --- Inline Add Card inside Decks page (professional design)
        st.markdown("---")
        st.subheader("Add Card to this Deck")
        deck_key = st.session_state.selected_deck.replace(" ", "_")
        left, right = st.columns([1, 1])
        with left:
            q_key = f"add_q_{deck_key}"
            # if a clear was requested, show empty input and remove the flag
            if st.session_state.get(f"clear_input_{deck_key}"):
                q = st.text_input("Search card name", value="", key=q_key, placeholder="e.g. blue-eyes white dragon")
                del st.session_state[f"clear_input_{deck_key}"]
            else:
                q = st.text_input("Search card name", value=st.session_state.get(q_key, ""), key=q_key, placeholder="e.g. blue-eyes white dragon")
            c1, c2 = st.columns(2)
            do_search = c1.button("Find", key=f"find_{deck_key}")
            clear = c2.button("Clear", key=f"clear_{deck_key}")

            if clear:
                # clear the widget value and matches
                # avoid assigning to st.session_state[q_key] directly after widget created
                st.session_state[f"matches_{deck_key}"] = []
                st.session_state[f"selected_{deck_key}"] = None
                # to clear the input, set a separate flag and rely on widget key to update next run
                st.session_state[f"clear_input_{deck_key}"] = True
                safe_rerun()

            if do_search:
                # read the current widget value from session_state (widget stores it)
                query_val = st.session_state.get(q_key, "").strip()
                matches = ensure_card_in_local_db(st.session_state.card_db, query_val)
                st.session_state[f"matches_{deck_key}"] = matches
                st.session_state[f"selected_{deck_key}"] = matches[0]["name"] if matches else None
                safe_rerun()

            st.write("#### Matches")
            matches = st.session_state.get(f"matches_{deck_key}", [])
            if matches:
                    names = [m["name"] for m in matches]
                    visible_names = names[:10]
                    # allow selecting multiple matches to add at once
                    picked_visible = st.multiselect("Select cards to add", visible_names, key=f"match_picker_{deck_key}")
                    extra_selected = []
                    if len(names) > 10:
                        with st.expander(f"More results ({len(names)-10})"):
                            extra_selected = st.multiselect("More matches", names[10:], key=f"more_{deck_key}")

                    # merge selections while preserving order and removing duplicates
                    merged = []
                    for nm in (picked_visible or []) + (extra_selected or []):
                        if nm not in merged:
                            merged.append(nm)
                    st.session_state[f"selected_{deck_key}"] = merged
            else:
                st.caption("Type a few letters and press Find.")
        with right:
            sel_names = st.session_state.get(f"selected_{deck_key}") or []
            selected_obj = None
            # preview the first selected item if available
            if sel_names:
                first = sel_names[0]
                for m in st.session_state.get(f"matches_{deck_key}", []):
                    if m["name"] == first:
                        selected_obj = m
                        break

            if not selected_obj:
                st.caption("Select card(s) to preview here. Multiple cards will be added when you press Add to Deck.")
            else:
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

                if full_bytes:
                    st.image(full_bytes, width=240)

                st.markdown(f"**Name:** {selected_obj.get('name')}")
                st.caption(f"Type: {selected_obj.get('type') or '-'}")
                st.caption(f"ATK/DEF: {selected_obj.get('atk', '-')}/{selected_obj.get('def', '-')}")
                st.caption(f"Level: {selected_obj.get('level', '-')}")
                st.caption(f"Race/Attr: {selected_obj.get('race', '-')}/{selected_obj.get('attribute', '-')}")

                with st.expander("Description", expanded=True):
                    st.write(selected_obj.get("description") or "(No description)")
                    st.write(selected_obj.get("description") or "(No description)")

        if st.button("Add to Deck", key=f"add_confirm_{deck_key}", use_container_width=True):
            sel_names = st.session_state.get(f"selected_{deck_key}") or []
            matches_list = st.session_state.get(f"matches_{deck_key}", [])
            name_to_obj = {m["name"]: m for m in matches_list}
            added = 0
            for nm in sel_names:
                obj = name_to_obj.get(nm)
                if not obj:
                    continue
                img_url = obj.get("image_url")
                img_bytes = download_image_to_bytes(img_url)
                full_bytes = img_bytes
                deck["cards"].append({
                    "name": obj.get("name"),
                    "description": obj.get("description"),
                    # store full artwork as `image` to show uncropped in previews
                    "image": full_bytes,
                    "full_image": full_bytes,
                    "type": obj.get("type"),
                    "atk": obj.get("atk"),
                    "def": obj.get("def"),
                    "level": obj.get("level"),
                    "race": obj.get("race"),
                    "attribute": obj.get("attribute"),
                    "id": obj.get("id"),
                })
                added += 1

            if added:
                save_decks_to_file(st.session_state.decks)
                st.success(f"Added {added} card(s) to deck.")
            else:
                st.info("No selected cards were added.")

            # clear selections
            st.session_state[f"matches_{deck_key}"] = []
            st.session_state[f"selected_{deck_key}"] = None
            safe_rerun()


# ======================================================
#  PAGE: ADD CARD
# ======================================================
elif st.session_state.page == "Add Card":
    if not st.session_state.selected_deck:
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.info("Pick a deck first (go to **Decks**).")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    deck = next((d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck), None)
    if deck is None:
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.warning("Selected deck not found. Return to Decks and pick a deck.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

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
            safe_rerun()

        if do_search:
            st.session_state.add_search_query = q
            matches = ensure_card_in_local_db(st.session_state.card_db, q)
            st.session_state.add_search_matches = matches
            st.session_state.add_selected_name = matches[0]["name"] if matches else None
            safe_rerun()

        st.write("#### 2) Pick the match (always open)")
        matches = st.session_state.add_search_matches
        if matches:
            names = [m["name"] for m in matches]
            show_count = min(10, len(names))
            visible_names = names[:show_count]

            st.markdown('<div class="match-list">', unsafe_allow_html=True)
            picked_visible = st.multiselect(
                "Select cards to add",
                visible_names,
                key="match_picker"
            )
            st.markdown('</div>', unsafe_allow_html=True)

            extra_selected = []
            if len(names) > 10:
                with st.expander(f"More results ({len(names) - 10})"):
                    extra_selected = st.multiselect("More matches", names[10:], key="more_matches_select")

            # merged selection
            merged = []
            for nm in (picked_visible or []) + (extra_selected or []):
                if nm not in merged:
                    merged.append(nm)
            st.session_state.add_selected_name = merged
        else:
            st.caption("Type a few letters and press **Find**.")

    with right:
        st.write("#### Preview")
        sel_names = st.session_state.add_selected_name or []
        selected_obj = None
        if sel_names:
            first = sel_names[0]
            for m in st.session_state.add_search_matches:
                if m["name"] == first:
                    selected_obj = m
                    break

        if not selected_obj:
            st.caption("Select card(s) to preview here. Multiple cards will be added when you press Confirm.")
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

        if full_bytes:
            st.image(full_bytes, width=240)

        st.markdown(f"**Name:** {selected_obj.get('name')}")
        st.caption(f"Type: {selected_obj.get('type') or '-'}")
        st.caption(f"ATK/DEF: {selected_obj.get('atk', '-')}/{selected_obj.get('def', '-')}")
        st.caption(f"Level: {selected_obj.get('level', '-')}")
        st.caption(f"Race/Attr: {selected_obj.get('race', '-')}/{selected_obj.get('attribute', '-')}")

        with st.expander("Description", expanded=True):
            st.write(selected_obj.get("description") or "(No description)")

        if st.button("Confirm Add to Deck", use_container_width=True):
            sel_names = st.session_state.add_selected_name or []
            matches_list = st.session_state.add_search_matches or []
            name_to_obj = {m["name"]: m for m in matches_list}
            added = 0
            for nm in sel_names:
                obj = name_to_obj.get(nm)
                if not obj:
                    continue
                img_url = obj.get("image_url")
                img_bytes = download_image_to_bytes(img_url)
                full_bytes = img_bytes
                deck["cards"].append({
                    "name": obj.get("name"),
                    "description": obj.get("description"),
                    "image": full_bytes,
                    "full_image": full_bytes,
                    "type": obj.get("type"),
                    "atk": obj.get("atk"),
                    "def": obj.get("def"),
                    "level": obj.get("level"),
                    "race": obj.get("race"),
                    "attribute": obj.get("attribute"),
                    "id": obj.get("id"),
                })
                added += 1

            if added:
                save_decks_to_file(st.session_state.decks)
                st.success(f"Added {added} card(s) to deck.")
            else:
                st.info("No selected cards were added.")

            st.session_state.add_search_matches = []
            st.session_state.add_selected_name = None
            safe_rerun()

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

    deck = next((d for d in st.session_state.decks if d["name"] == st.session_state.selected_deck), None)
    if deck is None:
        st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
        st.warning("Selected deck not found. Return to Decks and pick a deck.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    st.markdown("<div class='ygo-panel'>", unsafe_allow_html=True)
    st.subheader("Professional Quiz")

    if len(deck["cards"]) < 2:
        st.info("You need at least 2 cards in this deck for quiz mode.")
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    # Initialize quiz session state (2 MC per card)
    if "quiz_state" not in st.session_state or st.session_state.get("quiz_deck_name") != deck["name"]:
        indices = list(range(len(deck["cards"])))
        random.shuffle(indices)
        st.session_state.quiz_deck_name = deck["name"]
        st.session_state.quiz_state = {
            "order": indices,
            "pos": 0,
            "subq": 0,  # 0..1
            "score": 0.0,
            "total": len(deck["cards"]) * 2.0,
            "locked": False,
            "finished": False,
            "feedback": ""
        }
        # persistent choice sets and answers (so radios don't reshuffle each rerun)
        st.session_state.quiz_choices = {}
        st.session_state.quiz_answers = {}

    qs = st.session_state.quiz_state
    pos = qs["pos"]
    subq = qs["subq"]
    card_idx = qs["order"][pos]
    card = deck["cards"][card_idx]

    # helper to persist choices per card/subq
    def _persist_choices(key, make_fn):
        if key not in st.session_state.quiz_choices:
            st.session_state.quiz_choices[key] = make_fn()
        return st.session_state.quiz_choices[key]

    def _make_name_choices(correct_idx):
        all_names = [c["name"] for c in deck["cards"]]
        others = [n for i, n in enumerate(all_names) if i != correct_idx]
        wrong = random.sample(others, min(3, len(others))) if others else []
        choices = wrong + [deck["cards"][correct_idx]["name"]]
        random.shuffle(choices)
        return choices

    def _make_desc_choices(correct_idx):
        all_desc = [c.get("description") or "(No description)" for c in deck["cards"]]
        others = [d for i, d in enumerate(all_desc) if i != correct_idx]
        wrong = random.sample(others, min(3, len(others))) if others else []
        choices = wrong + [all_desc[correct_idx]]
        random.shuffle(choices)
        return choices

    # Progress
    progress = (pos + (subq / 2)) / len(deck["cards"])
    st.text(f"Progress: card {pos + 1} / {len(deck['cards'])} — Score: {qs['score']:.2f} / {qs['total']:.2f}")
    st.progress(min(max(progress, 0.0), 1.0))

    # Display card image and header
    cols = st.columns([1, 2])
    with cols[0]:
        if card.get("image"):
            st.image(card["image"], width=320)
        else:
            st.caption("No artwork saved for this card.")
    with cols[1]:
        st.markdown(f"### Question set for card #{pos + 1}")
    st.caption("Each card: 2 multiple-choice questions → total 2 points (1.2 + 0.8). Answer one question at a time.")

    locked = qs["locked"]

    # Widget key base (unique per displayed question)
    widget_key = f"w_{pos}_{subq}"
    choices_key = f"choices_{pos}_{subq}"
    ans_key = f"ans_{pos}_{subq}"

    # Sub-question 0: Identify from image (multiple choice) — weight 1.2
    if subq == 0:
        st.write("1) Identify the card from the image")
        choices = _persist_choices(choices_key, lambda: _make_name_choices(card_idx))
        picked = st.radio("Choose:", choices, key=widget_key, index=choices.index(st.session_state.quiz_answers.get(ans_key)) if ans_key in st.session_state.quiz_answers and st.session_state.quiz_answers[ans_key] in choices else 0, disabled=locked)
        if st.button("Submit Answer", key=f"submit_{pos}_0") and not locked:
            picked_val = st.session_state.get(widget_key)
            st.session_state.quiz_answers[ans_key] = picked_val
            qs["locked"] = True
            if picked_val == card["name"]:
                qs["score"] += 1.2
                qs["feedback"] = "Correct — +1.20 points"
            else:
                qs["feedback"] = f"Incorrect — correct: {card['name']}"
            safe_rerun()

    # Sub-question 1: Description recognition (multiple choice) — weight 0.8
    elif subq == 1:
        st.write("2) Which description matches this card?")
        choices = _persist_choices(choices_key, lambda: _make_desc_choices(card_idx))
        picked = st.radio("Choose description:", choices, key=widget_key, index=choices.index(st.session_state.quiz_answers.get(ans_key)) if ans_key in st.session_state.quiz_answers and st.session_state.quiz_answers[ans_key] in choices else 0, disabled=locked)
        if st.button("Submit Answer", key=f"submit_{pos}_1") and not locked:
            picked_val = st.session_state.get(widget_key)
            st.session_state.quiz_answers[ans_key] = picked_val
            qs["locked"] = True
            correct_desc = (card.get("description") or "(No description)").strip()
            if picked_val.strip() == correct_desc:
                qs["score"] += 0.8
                qs["feedback"] = "Correct — +0.80 points"
            else:
                qs["feedback"] = "Incorrect for description — +0.00"
            safe_rerun()

    # After a submission show feedback and navigation
    if qs["locked"]:
        st.info(qs["feedback"])
        ncol, qcol = st.columns([1, 1])
        if ncol.button("Next"):
            qs["locked"] = False
            qs["feedback"] = ""
            if qs["subq"] < 1:
                qs["subq"] += 1
            else:
                # move to next card or finish
                if qs["pos"] + 1 < len(qs["order"]):
                    qs["pos"] += 1
                    qs["subq"] = 0
                else:
                    qs["finished"] = True
            safe_rerun()
        if qcol.button("Quit & Grade"):
            qs["finished"] = True
            safe_rerun()

    # If quiz finished, show final grade
    if qs.get("finished"):
        st.markdown("---")
        final = qs["score"]
        total = qs["total"]
        pct = (final / total) * 100 if total else 0
        st.success(f"Quiz Complete — Score: {final:.2f} / {total:.2f} ({pct:.0f}%)")
        st.write("You can restart the quiz or return to Decks.")
        c1, c2 = st.columns(2)
        if c1.button("Restart Quiz"):
            # reset and start over
            del st.session_state["quiz_state"]
            if "quiz_choices" in st.session_state: del st.session_state["quiz_choices"]
            if "quiz_answers" in st.session_state: del st.session_state["quiz_answers"]
            safe_rerun()
        if c2.button("Back to Decks"):
            st.session_state.selected_deck = None
            st.session_state.page = "Decks"
            # clear quiz state so it restarts next time
            if "quiz_state" in st.session_state: del st.session_state["quiz_state"]
            if "quiz_choices" in st.session_state: del st.session_state["quiz_choices"]
            if "quiz_answers" in st.session_state: del st.session_state["quiz_answers"]
            safe_rerun()

    st.markdown("</div>", unsafe_allow_html=True)
