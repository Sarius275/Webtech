"""
Götter-Übersicht und Erstellungsfluss.

Warum/Wofür: Verwaltung der Götter inkl. mehrstufiger Erstellung und LLM-Integration.
"""
import streamlit as st
from uuid import UUID
from typing import List, Dict, Optional

from theogony.config import SESSION_KEYS, MYTHOLOGIES
from theogony.services.api import (
    get_user_gods,
    delete_god,
    create_god_with_llm,
    enhance_god_with_llm,
    get_current_user,
    update_god,
)

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]

st.set_page_config(page_title="⚡ Meine Götter", page_icon="⚡")


@st.cache_data(ttl=300)
def cached_get_user_gods(token: str) -> Optional[List[Dict]]:
    return get_user_gods(token)


@st.cache_data(ttl=300)
def cached_get_current_user(token: str) -> Optional[Dict]:
    return get_current_user(token)


def check_authentication() -> bool:
    """Prüft, ob der Benutzer angemeldet ist und zeigt ggf. Hinweise."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um Ihre Götter zu verwalten.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False
    return True


# ---------------------- Götter-Seite ---------------------- #

def show_gods_page() -> None:
    """Rendern der Götter-Übersicht oder des LLM-Erstellungsflusses."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        return

    st.title("⚡ Meine Götter")

    # LLM-Erstellungsmodus
    if st.session_state.get(KEY_CREATION_MODE, False):
        show_llm_god_creation()
        return

    gods = cached_get_user_gods(token)

    if gods:
        st.write(f"Sie haben **{len(gods)}** Götter erstellt:")
        for god in gods:
            god_id_str = god['id']
            is_editing = st.session_state.get(f"editing_{god_id_str}", False)

            # ---------- Bearbeitungsmodus ----------
            if is_editing:
                with st.container():
                    st.write(f"### ✏️ Bearbeite: {god['name']}")
                    with st.form(f"edit_god_form_{god_id_str}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            edit_name = st.text_input("Name:", value=god['name'], key=f"edit_name_{god_id_str}")
                            edit_domain = st.text_input("Zuständigkeitsbereich:", value=god['domain'],
                                                        key=f"edit_domain_{god_id_str}")
                            edit_description = st.text_area("Beschreibung:", value=god.get('description', ''),
                                                            key=f"edit_description_{god_id_str}", height=100)
                        with col2:
                            edit_personality = st.text_area("Persönlichkeit:", value=god.get('personality', ''),
                                                            key=f"edit_personality_{god_id_str}", height=80)
                            edit_powers = st.text_area("Kräfte:", value=god.get('powers', ''),
                                                       key=f"edit_powers_{god_id_str}", height=80)
                            edit_appearance = st.text_area("Erscheinung:", value=god.get('appearance', ''),
                                                           key=f"edit_appearance_{god_id_str}", height=80)

                        col_save, col_cancel = st.columns(2)
                        with col_cancel:
                            if st.form_submit_button("❌ Abbrechen"):
                                st.session_state[f"editing_{god_id_str}"] = False
                                st.rerun()
                        with col_save:
                            if st.form_submit_button("💾 Speichern", type="primary"):
                                if edit_name.strip() and edit_domain.strip():
                                    god_payload = {
                                        "name": edit_name.strip(),
                                        "domain": edit_domain.strip(),
                                        "description": edit_description.strip() or None,
                                        "personality": edit_personality.strip() or None,
                                        "powers": edit_powers.strip() or None,
                                        "appearance": edit_appearance.strip() or None,
                                    }
                                    success = update_god(token, UUID(god_id_str), god_payload)
                                    if success:
                                        st.success("✅ Gott erfolgreich gespeichert!")
                                        st.session_state[f"editing_{god_id_str}"] = False
                                        st.cache_data.clear()
                                        st.rerun()
                                    else:
                                        st.error("❌ Fehler beim Speichern!")
                                else:
                                    st.error("Name und Zuständigkeitsbereich sind Pflichtfelder!")
                st.write("---")

            # ---------- Normale Anzeige ----------
            else:
                with st.expander(f"{god['name']} ({god['mythology']})", expanded=False):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Zuständigkeitsbereich:** {god['domain']}")
                        for field in ['description', 'personality', 'powers', 'appearance']:
                            if god.get(field):
                                st.write(f"**{field.capitalize()}:** {god[field]}")

                        # KI-Verbesserung
                        with st.form(f"enhance_god_{god_id_str}"):
                            st.write("**🤖 KI-Verbesserung:**")
                            enhancement_request = st.text_area("Was soll verbessert werden?",
                                                               placeholder="z.B. 'Füge mehr Details hinzu'",
                                                               key=f"enhancement_{god_id_str}")
                            if st.form_submit_button("✨ Mit KI verbessern", type="secondary"):
                                if enhancement_request.strip():
                                    with st.spinner("KI verbessert den Gott..."):
                                        current_user = cached_get_current_user(token)
                                        if current_user:
                                            payload = {"content": enhancement_request}
                                            success = enhance_god_with_llm(token, UUID(god_id_str), payload)
                                            if success:
                                                st.success("Gott erfolgreich verbessert!")
                                                st.cache_data.clear()
                                                st.rerun()
                                            else:
                                                st.error("❌ Fehler beim KI-Enhancement")
                                else:
                                    st.warning("Bitte geben Sie an, was verbessert werden soll.")

                    with col2:
                        if st.button("✏️ Bearbeiten", key=f"edit_{god_id_str}"):
                            st.session_state[f"editing_{god_id_str}"] = True
                            st.rerun()

                        if st.button("🔄 Neu generieren", key=f"regenerate_{god_id_str}"):
                            with st.spinner("KI erstellt den Gott neu..."):
                                # alter Gott löschen
                                if delete_god(token, UUID(god_id_str)):
                                    basic_concept = god.get('description', f"Ein Gott des Bereichs {god['domain']}")[
                                        :200]
                                    god_payload = {
                                        "domain": god['domain'],
                                        "mythology": god['mythology'],
                                        "description": basic_concept,
                                        "name": god['name']
                                    }
                                    result = create_god_with_llm(token, god_payload)
                                    if result:
                                        st.success("🎉 Gott neu generiert!")
                                        st.cache_data.clear()
                                        st.rerun()
                                    else:
                                        st.error("❌ Fehler bei Neu-Generierung")
                                else:
                                    st.error("❌ Fehler beim Löschen des alten Gottes")

                        if st.button("🗑️ Löschen", key=f"delete_{god_id_str}"):
                            if delete_god(token, UUID(god_id_str)):
                                st.success("Gott gelöscht!")
                                st.cache_data.clear()
                                st.rerun()
                            else:
                                st.error("Fehler beim Löschen!")

                        if st.button("💬 Chat", key=f"chat_{god_id_str}"):
                            st.session_state[KEY_SELECTED_GOD] = god_id_str
                            st.switch_page("pages/chat.py")

    else:
        st.info("Sie haben noch keine Götter erstellt.")
        st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

    # Götter-Erstellung starten
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🤖 Gott mit KI erstellen", type="primary"):
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()


def show_llm_god_creation() -> None:
    """LLM-gestützte Götter-Erstellung mit allen Feldern."""
    st.subheader("🤖 Neuen Gott mit KI erstellen")
    st.info("Die KI erstellt den Gott basierend auf Ihren Eingaben mit authentischen mythologischen Details.")

    step = st.session_state.get(KEY_CREATION_STEP, 1)

    if step == 1:
        st.write("### Schritt 1: Grundkonzept")

        # -------------------- Mythologie Auswahl + Info --------------------
        mythology = st.selectbox(
            "Mythologie:",
            list(MYTHOLOGIES.keys()),
            format_func=lambda x: f"{MYTHOLOGIES[x]['flag']} {MYTHOLOGIES[x]['name']}",
            key="llm_mythology_select"
        )
        myth_info = MYTHOLOGIES.get(mythology)
        if myth_info:
            st.info(f"**{myth_info['name']}:** {myth_info['description']}")

        # -------------------- Formular für Götterdaten --------------------
        with st.form("llm_god_creation"):
            god_name = st.text_input("Name Ihres Gottes")
            basic_concept = st.text_area("Grundkonzept/Idee", placeholder="z.B. 'Ein Gott des Sturms'")
            domain = st.text_input("Zuständigkeitsbereich")

            # Optionale Felder
            personality = st.text_area("Persönlichkeit", height=80)
            appearance = st.text_area("Erscheinung", height=80)
            powers = st.text_area("Kräfte", height=80)
            background_story = st.text_area("Hintergrundgeschichte", height=150)

            col1, col2 = st.columns(2)
            with col1:
                if st.form_submit_button("❌ Abbrechen"):
                    st.session_state[KEY_CREATION_MODE] = False
                    st.session_state[KEY_CREATION_STEP] = 1
                    st.rerun()
            with col2:
                if st.form_submit_button("🤖 KI-Gott erstellen", type="primary"):
                    # -------------------- Payload erstellen --------------------
                    god_payload = {
                        "name": god_name.strip() or None,
                        "mythology": mythology.strip() or None,
                        "domain": domain.strip() or None,
                        "description": basic_concept.strip() or None,
                        "personality": personality.strip() or None,
                        "appearance": appearance.strip() or None,
                        "powers": powers.strip() or None,
                        "background_story": background_story.strip() or None
                    }

                    # -------------------- Pflichtfelder prüfen --------------------
                    if not god_payload["name"] or not god_payload["mythology"] or not god_payload["domain"]:
                        st.warning("Bitte füllen Sie alle Pflichtfelder (Name, Mythologie, Domain) aus.")
                    else:
                        token = st.session_state.get(KEY_USER_TOKEN)
                        result = create_god_with_llm(token, god_payload)
                        if result:
                            st.success("🎉 Ihr Gott wurde erfolgreich von der KI erstellt!")
                            st.cache_data.clear()
                            st.session_state[KEY_CREATION_MODE] = False
                            st.session_state[KEY_CREATION_STEP] = 1
                            st.rerun()
                        else:
                            st.error("❌ Fehler bei der KI-Erstellung")


if not check_authentication():
    st.stop()
else:
    show_gods_page()
