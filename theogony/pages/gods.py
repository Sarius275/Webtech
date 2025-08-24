"""
Götter-Übersicht und Erstellungsfluss.

Warum/Wofür: Verwaltung der Götter inkl. mehrstufiger Erstellung und LLM-Integration.
"""
import streamlit as st
from uuid import UUID

from theogony.config import SESSION_KEYS, MYTHOLOGIES
from theogony.services.api import get_user_gods, delete_god, create_god, create_god_with_llm, enhance_god_with_llm, get_current_user

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]


def show_gods_page() -> None:
    """Rendern der Götter-Übersicht oder des Erstellungsflusses."""
    st.title("⚡ Meine Götter")

    if st.session_state.get(KEY_CREATION_MODE, False):
        show_god_creation()
        return

    token = st.session_state.get(KEY_USER_TOKEN)
    gods = get_user_gods(token)

    if gods:
        st.write(f"Sie haben **{len(gods)}** Götter erstellt:")
        for god in gods:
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

                    # LLM-Verbesserungs-Interface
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
                                            UUID(current_user['id']),  # String zu UUID konvertieren
                                            UUID(god['id']),           # String zu UUID konvertieren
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
                    if st.button("🗑️ Löschen", key=f"delete_{god['id']}"):
                        if delete_god(token, god['id']):
                            st.success("Gott gelöscht!")
                            st.rerun()
                        else:
                            st.error("Fehler beim Löschen!")
                    if st.button("💬 Chat", key=f"chat_{god['id']}"):
                        st.session_state[KEY_SELECTED_GOD] = god['id']
                        st.info("Öffnen Sie links den Chat, um fortzufahren.")
    else:
        st.info("Sie haben noch keine Götter erstellt.")
        st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("➕ Gott manuell erstellen"):
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.session_state["creation_type"] = "manual"
            st.rerun()
    with col2:
        if st.button("🤖 Gott mit KI erstellen", type="primary"):
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.session_state["creation_type"] = "llm"
            st.rerun()


def show_god_creation() -> None:
    """Mehrstufiger Erstellungsfluss für einen neuen Gott."""
    creation_type = st.session_state.get("creation_type", "manual")

    if creation_type == "llm":
        show_llm_god_creation()
    else:
        show_manual_god_creation()


def show_llm_god_creation() -> None:
    """LLM-gestützte Götter-Erstellung."""
    st.subheader("🤖 Neuen Gott mit KI erstellen")
    st.info("Die KI wird Ihren Gott basierend auf Ihren Eingaben vollständig ausarbeiten und dabei Wikipedia-Recherche für authentische mythologische Details nutzen.")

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
                if st.form_submit_button("🤖 KI-Gott erstellen", type="primary", disabled=not (mythology and basic_concept and domain)):
                    token = st.session_state.get(KEY_USER_TOKEN)
                    current_user = get_current_user(token)

                    if current_user:
                        with st.spinner("KI erstellt Ihren Gott... Dies kann einen Moment dauern."):
                            result = create_god_with_llm(
                                token,
                                UUID(current_user['id']),  # String zu UUID konvertieren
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


def show_manual_god_creation() -> None:
    """Manuelle Götter-Erstellung (bestehender 3-Schritt-Prozess)."""
    st.subheader("🏛️ Neuen Gott manuell erstellen")
    step = st.session_state.get(KEY_CREATION_STEP, 1)
    if step == 1:
        show_god_creation_step1()
    elif step == 2:
        show_god_creation_step2()
    elif step == 3:
        show_god_creation_step3()


def show_god_creation_step1() -> None:
    """Schritt 1: Mythologie auswählen."""
    st.write("### Schritt 1: Mythologie wählen")
    st.write("Wählen Sie die mythologische Tradition, aus der Ihr Gott stammen soll:")

    mythology = st.selectbox(
        "Mythologie:",
        list(MYTHOLOGIES.keys()),
        format_func=lambda x: f"{MYTHOLOGIES[x]['flag']} {MYTHOLOGIES[x]['name']}",
        key="mythology_select",
    )

    if mythology:
        myth_info = MYTHOLOGIES[mythology]
        st.info(f"**{myth_info['name']}:** {myth_info['description']}")
        st.write("**Typische Gottheiten dieser Mythologie:**")
        examples = {
            "griechisch": ["Zeus (Himmel)", "Athena (Weisheit)", "Poseidon (Meer)", "Apollo (Sonne)"],
            "nordisch": ["Odin (Krieg/Weisheit)", "Thor (Donner)", "Freya (Liebe)", "Loki (Schabernack)"],
            "aegyptisch": ["Ra (Sonne)", "Isis (Magie)", "Anubis (Tod)", "Thoth (Weisheit)"],
            "keltisch": ["Brigid (Schmiedekunst)", "Cernunnos (Natur)", "Morrigan (Krieg)", "Lugh (Licht)"],
            "hindu": ["Brahma (Schöpfung)", "Vishnu (Erhaltung)", "Shiva (Zerstörung)", "Ganesha (Weisheit)"],
            "aztekisch": ["Quetzalcoatl (Wind)", "Tlaloc (Regen)", "Tezcatlipoca (Nacht)", "Xochiquetzal (Liebe)"],
        }
        if mythology in examples:
            for example in examples[mythology]:
                st.write(f"• {example}")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("❌ Abbrechen"):
            st.session_state[KEY_CREATION_MODE] = False
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()
    with col2:
        if st.button("➡️ Weiter", disabled=not mythology):
            st.session_state["selected_mythology"] = mythology
            st.session_state[KEY_CREATION_STEP] = 2
            st.rerun()


def show_god_creation_step2() -> None:
    """Schritt 2: Grundinformationen."""
    st.write("### Schritt 2: Grundinformationen")
    mythology = st.session_state.get("selected_mythology", "")
    st.write(f"**Gewählte Mythologie:** {MYTHOLOGIES[mythology]['flag']} {MYTHOLOGIES[mythology]['name']}")

    with st.form("god_basic_info"):
        st.write("Definieren Sie die Grundeigenschaften Ihres Gottes:")
        name = st.text_input("Name des Gottes*", placeholder="z.B. Thorian, Athenis, Rakor...")
        domain = st.text_input("Zuständigkeitsbereich*", placeholder="z.B. Donner und Sturm, Weisheit und Strategie...")
        description = st.text_area("Kurze Beschreibung", placeholder="Allgemeine Beschreibung des Gottes...")
        col1, col2 = st.columns(2)
        with col1:
            if st.form_submit_button("⬅️ Zurück"):
                st.session_state[KEY_CREATION_STEP] = 1
                st.rerun()
        with col2:
            if st.form_submit_button("➡️ Weiter", disabled=not (name and domain)):
                st.session_state["god_name"] = name
                st.session_state["god_domain"] = domain
                st.session_state["god_description"] = description
                st.session_state[KEY_CREATION_STEP] = 3
                st.rerun()


def show_god_creation_step3() -> None:
    """Schritt 3: Detaillierte Eigenschaften."""
    st.write("### Schritt 3: Detaillierte Eigenschaften")

    name = st.session_state.get("god_name", "")
    domain = st.session_state.get("god_domain", "")
    st.write(f"**Gott:** {name}")
    st.write(f"**Zuständigkeit:** {domain}")

    with st.form("god_details"):
        st.write("Verleihen Sie Ihrem Gott Tiefe und Persönlichkeit:")
        personality = st.text_area("Persönlichkeit")
        appearance = st.text_area("Aussehen")
        powers = st.text_area("Kräfte und Fähigkeiten")
        background_story = st.text_area("Hintergrundgeschichte")

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.form_submit_button("⬅️ Zurück"):
                st.session_state[KEY_CREATION_STEP] = 2
                st.rerun()
        with col2:
            if st.form_submit_button("❌ Abbrechen"):
                st.session_state[KEY_CREATION_MODE] = False
                st.session_state[KEY_CREATION_STEP] = 1
                for key in ["selected_mythology", "god_name", "god_domain", "god_description"]:
                    if key in st.session_state:
                        del st.session_state[key]
                st.rerun()
        with col3:
            if st.form_submit_button("✨ Gott erschaffen", type="primary"):
                token = st.session_state.get(KEY_USER_TOKEN)
                god_data = {
                    "name": name,
                    "mythology": st.session_state.get("selected_mythology", ""),
                    "domain": domain,
                    "description": st.session_state.get("god_description", "") or None,
                    "personality": personality or None,
                    "appearance": appearance or None,
                    "powers": powers or None,
                    "background_story": background_story or None,
                }
                created = create_god(token, god_data)
                if created:
                    st.success(f"🎉 {name} wurde erfolgreich erschaffen!")
                    st.balloons()
                    st.session_state[KEY_CREATION_MODE] = False
                    st.session_state[KEY_CREATION_STEP] = 1
                    for key in ["selected_mythology", "god_name", "god_domain", "god_description"]:
                        if key in st.session_state:
                            del st.session_state[key]
                    st.rerun()
                else:
                    st.error("❌ Fehler beim Erstellen des Gottes. Möglicherweise existiert bereits ein Gott mit diesem Namen.")
