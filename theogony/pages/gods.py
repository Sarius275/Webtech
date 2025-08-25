"""
Götter-Übersicht und Erstellungsfluss.

Warum/Wofür: Verwaltung der Götter inkl. mehrstufiger Erstellung und LLM-Integration.
"""
import streamlit as st
from uuid import UUID

from theogony.config import SESSION_KEYS, MYTHOLOGIES
from theogony.services.api import get_user_gods, delete_god, create_god_with_llm, enhance_god_with_llm, get_current_user, update_god

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]

# Konfiguriere die Seite
st.set_page_config(page_title="⚡ Meine Götter", page_icon="⚡")


def check_authentication():
    """Prüft ob der Benutzer angemeldet ist."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um Ihre Götter zu verwalten.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False
    return True


def show_gods_page() -> None:
    """Rendern der Götter-Übersicht oder des Erstellungsflusses."""
    # Prüfe Login-Status
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um Ihre Götter zu verwalten.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return

    st.title("⚡ Meine Götter")

    if st.session_state.get(KEY_CREATION_MODE, False):
        show_god_creation()
        return

    token = st.session_state.get(KEY_USER_TOKEN)
    gods = get_user_gods(token)

    if gods:
        st.write(f"Sie haben **{len(gods)}** Götter erstellt:")
        for god in gods:
            # Prüfe ob dieser Gott gerade bearbeitet wird
            is_editing = st.session_state.get(f"editing_{god['id']}", False)

            if is_editing:
                # Bearbeitungsmodus
                with st.container():
                    st.write(f"### ✏️ Bearbeite: {god['name']}")

                    with st.form(f"edit_god_form_{god['id']}"):
                        col1, col2 = st.columns(2)

                        with col1:
                            edit_name = st.text_input(
                                "Name:",
                                value=god['name'],
                                key=f"edit_name_{god['id']}"
                            )
                            edit_domain = st.text_input(
                                "Zuständigkeitsbereich:",
                                value=god['domain'],
                                key=f"edit_domain_{god['id']}"
                            )
                            edit_description = st.text_area(
                                "Beschreibung:",
                                value=god.get('description', ''),
                                key=f"edit_description_{god['id']}",
                                height=100
                            )

                        with col2:
                            edit_personality = st.text_area(
                                "Persönlichkeit:",
                                value=god.get('personality', ''),
                                key=f"edit_personality_{god['id']}",
                                height=80
                            )
                            edit_powers = st.text_area(
                                "Kräfte:",
                                value=god.get('powers', ''),
                                key=f"edit_powers_{god['id']}",
                                height=80
                            )
                            edit_appearance = st.text_area(
                                "Erscheinung:",
                                value=god.get('appearance', ''),
                                key=f"edit_appearance_{god['id']}",
                                height=80
                            )

                        col_save, col_cancel = st.columns(2)
                        with col_cancel:
                            if st.form_submit_button("❌ Abbrechen"):
                                st.session_state[f"editing_{god['id']}"] = False
                                st.rerun()

                        with col_save:
                            if st.form_submit_button("💾 Speichern", type="primary"):
                                if edit_name.strip() and edit_domain.strip():
                                    success = update_god(
                                        token,
                                        UUID(god['id']),
                                        edit_name.strip(),
                                        edit_domain.strip(),
                                        edit_description.strip() if edit_description.strip() else None,
                                        edit_personality.strip() if edit_personality.strip() else None,
                                        edit_powers.strip() if edit_powers.strip() else None,
                                        edit_appearance.strip() if edit_appearance.strip() else None
                                    )

                                    if success:
                                        st.success("✅ Gott erfolgreich gespeichert!")
                                        st.session_state[f"editing_{god['id']}"] = False
                                        st.rerun()
                                    else:
                                        st.error("❌ Fehler beim Speichern!")
                                else:
                                    st.error("Name und Zuständigkeitsbereich sind Pflichtfelder!")

                st.write("---")

            else:
                # Normale Anzeige
                with st.expander(f"{god['name']} ({god['mythology']})", expanded=False):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Zuständigkeitsbereich:** {god['domain']}")
                        if god.get('description'):
                            st.write(f"**Beschreibung:** {god['description']}")
                        if god.get('personality'):
                            st.write(f"**Persönlichkeit:** {god['personality']}")
                        if god.get('powers'):
                            st.write(f"**Kräfte:** {god['powers']}")

                        with st.form(f"enhance_god_{god['id']}"):
                            st.write("**🤖 KI-Verbesserung:**")
                            enhancement_request = st.text_area(
                                "Was soll verbessert werden?",
                                placeholder="z.B. 'Füge mehr Details zur Hintergrundgeschichte hinzu' oder 'Verbessere die Persönlichkeitsbeschreibung'",
                                key=f"enhancement_{god['id']}"
                            )
                            if st.form_submit_button("✨ Mit KI verbessern", type="secondary"):
                                if enhancement_request.strip():
                                    with st.spinner("KI verbessert den Gott..."):
                                        current_user = get_current_user(token)
                                        if current_user:
                                            result = enhance_god_with_llm(
                                                token,
                                                UUID(god['id']),
                                                enhancement_request
                                            )
                                            if result.get("success"):
                                                st.success("Gott erfolgreich verbessert!")
                                                st.rerun()
                                            else:
                                                st.error(f"Fehler: {result.get('error', 'Unbekannter Fehler')}")
                                else:
                                    st.warning("Bitte geben Sie an, was verbessert werden soll.")

                    with col2:
                        if st.button("✏️ Bearbeiten", key=f"edit_{god['id']}"):
                            st.session_state[f"editing_{god['id']}"] = True
                            st.rerun()

                        if st.button("🔄 Neu generieren", key=f"regenerate_{god['id']}",
                                     help="Gott mit denselben Grunddaten komplett neu erstellen"):
                            if st.session_state.get(f"confirm_regenerate_{god['id']}", False):
                                # Bestätigung erhalten, führe Regenerierung aus
                                with st.spinner("KI erstellt den Gott neu... Dies kann einen Moment dauern."):
                                    current_user = get_current_user(token)
                                    if current_user:
                                        # Erstelle Grundkonzept aus bestehenden Daten
                                        basic_concept = f"Ein Gott/eine Göttin des Bereichs {god['domain']}"
                                        if god.get('description'):
                                            basic_concept = god['description'][:200] + "..." if len(
                                                god['description']) > 200 else god['description']

                                        # Rufe create_god_with_llm auf
                                        result = create_god_with_llm(
                                            token,
                                            basic_concept,
                                            god['mythology'],
                                            god['domain']
                                        )

                                        if result.get("success"):
                                            # Lösche den alten Gott nach erfolgreicher Erstellung
                                            if delete_god(token, UUID(god['id'])):
                                                st.success("🎉 Gott wurde erfolgreich neu generiert!")
                                                st.balloons()
                                            else:
                                                st.success(
                                                    "🎉 Neuer Gott erstellt! (Alter Gott konnte nicht gelöscht werden)")

                                            # Bestätigungsstatus zurücksetzen
                                            if f"confirm_regenerate_{god['id']}" in st.session_state:
                                                del st.session_state[f"confirm_regenerate_{god['id']}"]
                                            st.rerun()
                                        else:
                                            st.error(
                                                f"❌ Fehler bei der Neu-Generierung: {result.get('error', 'Unbekannter Fehler')}")
                                            # Bestätigungsstatus zurücksetzen
                                            if f"confirm_regenerate_{god['id']}" in st.session_state:
                                                del st.session_state[f"confirm_regenerate_{god['id']}"]
                            else:
                                # Bestätigung anfordern
                                st.session_state[f"confirm_regenerate_{god['id']}"] = True
                                st.warning(
                                    "⚠️ Sind Sie sicher? Der Gott wird komplett neu erstellt und alle aktuellen Details gehen verloren. Klicken Sie erneut auf 'Neu generieren' zum Bestätigen.")
                                st.rerun()

                        if st.button("🗑️ Löschen", key=f"delete_{god['id']}"):
                            if delete_god(token, god['id']):
                                st.success("Gott gelöscht!")
                                st.rerun()
                            else:
                                st.error("Fehler beim Löschen!")
                        if st.button("💬 Chat", key=f"chat_{god['id']}"):
                            st.session_state[KEY_SELECTED_GOD] = god['id']
                            # Automatischer Seitenwechsel zum Chat
                            st.switch_page("pages/chat.py")
    else:
        st.info("Sie haben noch keine Götter erstellt.")
        st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🤖 Gott mit KI erstellen", type="primary"):
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.session_state["creation_type"] = "llm"
            st.rerun()


def show_god_creation() -> None:
    """LLM-gestützte Götter-Erstellung (Standard)."""
    show_llm_god_creation()


def show_llm_god_creation() -> None:
    """LLM-gestützte Götter-Erstellung."""
    st.subheader("🤖 Neuen Gott mit KI erstellen")
    st.info(
        "Die KI wird Ihren Gott basierend auf Ihren Eingaben vollständig ausarbeiten und dabei Wikipedia-Recherche für authentische mythologische Details nutzen.")

    step = st.session_state.get(KEY_CREATION_STEP, 1)

    if step == 1:
        st.write("### Schritt 1: Grundkonzept")

        with st.form("llm_god_creation"):
            mythology = st.selectbox(
                "Mythologie:",
                list(MYTHOLOGIES.keys()),
                format_func=lambda x: f"{MYTHOLOGIES[x]['flag']} {MYTHOLOGIES[x]['name']}",
                key="llm_mythology_select",
            )

            if mythology:
                myth_info = MYTHOLOGIES[mythology]
                st.info(f"**{myth_info['name']}:** {myth_info['description']}")

            basic_concept = st.text_area(
                "Grundkonzept/Idee für Ihren Gott:",
                placeholder="z.B. 'Ein Gott des Sturms und der Seefahrt' oder 'Eine Göttin der Heilkunst und Träume'",
                help="Beschreiben Sie in wenigen Worten, was für einen Gott Sie sich vorstellen."
            )

            domain = st.text_input(
                "Zuständigkeitsbereich:",
                placeholder="z.B. Sturm und Meer, Heilung und Träume, Krieg und Ehre..."
            )

            col1, col2 = st.columns(2)
            with col1:
                if st.form_submit_button("❌ Abbrechen"):
                    st.session_state[KEY_CREATION_MODE] = False
                    st.session_state[KEY_CREATION_STEP] = 1
                    if "creation_type" in st.session_state:
                        del st.session_state["creation_type"]
                    st.rerun()
            with col2:
                if st.form_submit_button("🤖 KI-Gott erstellen", type="primary",
                                         disabled=not (mythology and basic_concept and domain)):
                    token = st.session_state.get(KEY_USER_TOKEN)
                    current_user = get_current_user(token)

                    if current_user:
                        with st.spinner("KI erstellt Ihren Gott... Dies kann einen Moment dauern."):
                            result = create_god_with_llm(
                                token,
                                basic_concept,
                                mythology,
                                domain
                            )

                            if result.get("success"):
                                st.success("🎉 Ihr Gott wurde erfolgreich von der KI erstellt!")
                                st.balloons()
                                st.session_state[KEY_CREATION_MODE] = False
                                st.session_state[KEY_CREATION_STEP] = 1
                                if "creation_type" in st.session_state:
                                    del st.session_state["creation_type"]
                                st.rerun()
                            else:
                                st.error(f"❌ Fehler bei der KI-Erstellung: {result.get('error', 'Unbekannter Fehler')}")
                    else:
                        st.error("Fehler beim Abrufen der Benutzerinformationen!")


# Hauptfunktion für diese Seite
if not check_authentication():
    st.stop()
else:
    show_gods_page()
