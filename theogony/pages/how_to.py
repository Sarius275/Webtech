"""
How-to-Use Seite.

Warum/Wofür: Anleitung für Nutzer, getrennt von der Hauptlogik.
"""
import streamlit as st


def show_how_to_use() -> None:
    """Rendern der How-to-Use Anleitung."""
    st.title("❓ How-to-Use - Theogony Anleitung")
    st.write("Willkommen bei Theogony! Diese Anleitung hilft Ihnen dabei, das Beste aus der Anwendung herauszuholen.")

    tab1, tab2, tab3, tab4 = st.tabs(["🏛️ Götter erstellen", "💬 Chat", "🎯 Tipps", "🔧 Funktionen"])

    with tab1:
        st.subheader("⚡ Götter erstellen")
        st.write("### Schritt-für-Schritt Anleitung:")
        st.write("**1. Mythologie wählen**")
        st.write("- Wählen Sie aus 6 verschiedenen Mythologien")
        st.write("- Jede Mythologie hat ihre eigenen Charakteristika")
        st.write("- Beispiele werden zur Inspiration angezeigt")
        st.write("**2. Grundinformationen**")
        st.write("- **Name:** Wählen Sie einen einprägsamen Namen")
        st.write("- **Domäne:** Wofür ist Ihr Gott zuständig?")
        st.write("- **Beschreibung:** Optional, aber empfohlen")
        st.write("**3. Detaillierte Eigenschaften**")
        st.write("- **Persönlichkeit:** Wie verhält sich Ihr Gott?")
        st.write("- **Aussehen:** Besondere Merkmale oder Attribute")
        st.write("- **Kräfte:** Welche besonderen Fähigkeiten?")
        st.write("- **Hintergrundgeschichte:** Die Herkunft Ihres Gottes")
        with st.expander("💡 Kreativitäts-Tipps für Götter"):
            st.write(
                "- **Einzigartige Domänen:** Nicht nur 'Krieg' oder 'Liebe' - wie wäre es mit 'Vergessene Träume' oder 'Digitale Verbindungen'?")
            st.write(
                "- **Komplexe Persönlichkeiten:** Götter können Widersprüche haben - weise aber ungeduldig, gütig aber streng")
            st.write("- **Moderne Elemente:** Auch antike Götter können moderne Probleme verstehen")
            st.write("- **Schwächen:** Auch Götter haben Grenzen - das macht sie interessanter")

    with tab2:
        st.subheader("💬 Chat mit Göttern")
        st.write("### So funktioniert der Chat:")
        st.write("**1. Gott auswählen**")
        st.write("- Wählen Sie einen Ihrer erstellten Götter aus")
        st.write("- Sehen Sie dessen Eigenschaften in der Seitenleiste")
        st.write("**2. Chat erstellen oder auswählen**")
        st.write("- Erstellen Sie einen neuen Chat oder wählen Sie einen bestehenden")
        st.write("- Jeder Chat hat eine eigene Historie")
        st.write("**3. Unterhaltung führen**")
        st.write("- Schreiben Sie Ihre Nachricht in das Textfeld")
        st.write("- Der Gott antwortet basierend auf seiner Persönlichkeit")
        st.write("- Die KI berücksichtigt die Chat-Historie")
        with st.expander("🗣️ Chat-Tipps"):
            st.write("- **Direkte Ansprache:** Sprechen Sie den Gott direkt an")
            st.write("- **Offene Fragen:** Fragen Sie nach Meinungen, Geschichten oder Ratschlägen")
            st.write("- **Rollenspiel:** Versetzen Sie sich in die mythologische Welt")
            st.write("- **Geduld:** Komplexe Antworten brauchen etwas Zeit")

    with tab3:
        st.subheader("🎯 Tipps für beste Ergebnisse")
        col1, col2 = st.columns(2)
        with col1:
            st.write("**✅ Do's:**")
            st.write("- Detaillierte Götterbeschreibungen erstellen")
            st.write("- Klare, spezifische Fragen stellen")
            st.write("- Den mythologischen Kontext respektieren")
            st.write("- Geduldig auf Antworten warten")
            st.write("- Verschiedene Gesprächsthemen ausprobieren")
        with col2:
            st.write("**❌ Don'ts:**")
            st.write("- Zu kurze oder unspezifische Beschreibungen")
            st.write("- Unhöfliche oder unangemessene Nachrichten")
            st.write("- Zu viele Chats gleichzeitig führen")
            st.write("- Erwarten, dass Götter alles wissen")
            st.write("- Die Persönlichkeit des Gottes ignorieren")

    with tab4:
        st.subheader("🔧 Verfügbare Funktionen")
        st.write("### Navigation:")
        st.write("- **🏠 Startseite:** Überblick und Schnellzugriff")
        st.write("- **⚡ Meine Götter:** Götter verwalten und erstellen")
        st.write("- **💬 Chat:** Mit Göttern kommunizieren")
        st.write("- **❓ How-to-Use:** Diese Anleitung")
        st.write("- **👤 Account:** Kontoverwaltung")
        st.write("### Götter-Management:")
        st.write("- **Erstellen:** 3-Schritt-Prozess mit Anleitung")
        st.write("- **Anzeigen:** Übersicht aller Ihrer Götter")
        st.write("- **Löschen:** Götter dauerhaft entfernen")
        st.write("- **Chat-Zugriff:** Direkt aus der Götter-Liste")
        st.write("### Chat-Features:")
        st.write("- **Multiple Chats:** Verschiedene Gespräche pro Gott")
        st.write("- **Chat-Historie:** Alle Nachrichten werden gespeichert")
        st.write("- **KI-Integration:** Intelligente, kontextuelle Antworten")
        st.write("- **Echtzeit:** Sofortige Antworten des Gottes")
        with st.expander("🔮 Geplante Features"):
            st.write("- **Erweiterte Götter-Editierung**")
            st.write("- **Götter-zu-Götter Gespräche**")
            st.write("- **Export von Chat-Historien**")
            st.write("- **Erweiterte Mythologie-Integration**")
