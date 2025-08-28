"""
Götter-Übersicht und Erstellungsfluss.

Warum/Wofür: Verwaltung der Götter inkl. LLM-Integration.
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
    """Rendern der Götter-Übersicht oder des LLM-Erstellungsmodus."""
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

            # ---------- Bearbeitungsmodus ---------- #
            if is_editing:
                show_god_edit_form(token, god)
            else:
                show_god_display(token, god)

    else:
        st.info("Sie haben noch keine Götter erstellt.")
        st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

    # Götter-Erstellung starten
    if st.button("🤖 Gott mit KI erstellen", type="primary"):
        st.session_state[KEY_CREATION_MODE] = True
        st.rerun()


def show_god_edit_form(token: str, god: Dict) -> None:
    """Bearbeitungsformular für bestehende Götter."""
    god_id_str = god['id']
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
                edit_background = st.text_area("Hintergrundgeschichte:", value=god.get('background_story', ''),
                                               key=f"edit_background_{god_id_str}", height=80)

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
                            "mythology": god['mythology'],
                            "domain": edit_domain.strip(),
                            "description": edit_description.strip() or None,
                            "personality": edit_personality.strip() or None,
                            "powers": edit_powers.strip() or None,
                            "appearance": edit_appearance.strip() or None,
                            "background_story": edit_background.strip() or None,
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


def show_god_display(token: str, god: Dict) -> None:
    """Anzeige eines Gottes mit Optionen zum Bearbeiten und LLM-Enhancement."""
    god_id_str = god['id']
    with st.expander(f"{god['name']} ({god['mythology']})", expanded=False):
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write(f"**Zuständigkeitsbereich:** {god['domain']}")
            st.write(f"**Grundkonzept:** {god.get('description', '-')}")

            # LLM-Verbesserung
            enhancement_request = st.text_area(
                "🤖 KI-Verbesserung (optional):",
                placeholder="Was soll verbessert werden?",
                key=f"enhancement_{god_id_str}"
            )
            if st.button("✨ Mit KI verbessern", key=f"enhance_btn_{god_id_str}"):
                if enhancement_request.strip():
                    with st.spinner("KI verbessert den Gott..."):
                        success = enhance_god_with_llm(token, UUID(god_id_str), enhancement_request.strip())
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
                    if delete_god(token, UUID(god_id_str)):
                        basic_concept = god.get('description', f"Ein Gott des Bereichs {god['domain']}")
                        god_payload = {
                            "name": god['name'],
                            "domain": god['domain'],
                            "mythology": god['mythology'],
                            "description": basic_concept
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


def show_llm_god_creation() -> None:
    """LLM-gestützte Götter-Erstellung (nur benötigte Felder)."""
    st.subheader("🤖 Neuen Gott mit KI erstellen")
    st.info("Die KI erstellt den Gott basierend auf Ihren Eingaben.")

    # Mythologie-Auswahl
    mythology = st.selectbox(
        "Mythologie:",
        list(MYTHOLOGIES.keys()),
        format_func=lambda x: f"{MYTHOLOGIES[x]['flag']} {MYTHOLOGIES[x]['name']}",
        key="llm_mythology_select"
    )

    with st.form("llm_god_creation"):
        god_name = st.text_input("Name Ihres Gottes")
        domain = st.text_input("Zuständigkeitsbereich")
        basic_concept = st.text_area("Grundkonzept/Idee", placeholder="z.B. 'Ein Gott des Sturms'")

        col1, col2 = st.columns(2)
        with col1:
            if st.form_submit_button("❌ Abbrechen"):
                st.session_state[KEY_CREATION_MODE] = False
                st.rerun()
        with col2:
            if st.form_submit_button("🤖 KI-Gott erstellen", type="primary"):
                if not god_name.strip() or not mythology.strip() or not domain.strip() or not basic_concept.strip():
                    st.warning("Bitte füllen Sie alle Pflichtfelder aus (Name, Mythologie, Domain, Grundkonzept).")
                else:
                    god_payload = {
                        "name": god_name.strip(),
                        "mythology": mythology.strip(),
                        "domain": domain.strip(),
                        "description": basic_concept.strip()
                    }
                    token = st.session_state.get(KEY_USER_TOKEN)
                    result = create_god_with_llm(token, god_payload)
                    if result:
                        st.success("🎉 Ihr Gott wurde erfolgreich erstellt!")
                        st.cache_data.clear()
                        st.session_state[KEY_CREATION_MODE] = False
                        st.rerun()
                    else:
                        st.error("❌ Fehler bei der KI-Erstellung")


if not check_authentication():
    st.stop()
else:
    show_gods_page()
